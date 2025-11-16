import json
import base64
from datetime import datetime
import requests
from io import BytesIO
from PIL import Image
import openai
import re

# ------------------------------------------------------------
# Funções Auxiliares
# ------------------------------------------------------------
def gerar_imagem_base64(url_imagem):
    if not url_imagem: return None
    try:
        response = requests.get(url_imagem, timeout=15)
        response.raise_for_status()
        image = Image.open(BytesIO(response.content))
        buffered = BytesIO()
        image.save(buffered, format="PNG")
        return base64.b64encode(buffered.getvalue()).decode('utf-8')
    except Exception as e:
        print(f"Erro ao converter imagem em base64: {e}")
        return None

def obter_roupas_usuario(usuario_id, db):
    roupas_db = db.execute('''
        SELECT id, usuario_id, nome, LOWER(categoria) AS categoria, LOWER(subtipo) AS subtipo, 
               LOWER(cor) AS cor, LOWER(tecido) AS tecido, LOWER(estacao_ideal) AS estacao_ideal, 
               LOWER(ocasiao_especifica) AS ocasiao_especifica, LOWER(genero_uso) AS genero_uso, 
               LOWER(faixa_etaria_uso) AS faixa_etaria_uso, marca, detalhes, data_criacao, foto_uri, recusada
        FROM roupas
        WHERE usuario_id = ?
    ''', (usuario_id,)).fetchall()

    resultado = []
    for row in roupas_db:
        roupa = dict(row)
        # converte data_criacao para string YYYY-MM-DD
        if isinstance(roupa.get("data_criacao"), datetime):
            roupa["data_criacao"] = roupa["data_criacao"].strftime("%Y-%m-%d")

        # converte foto_uri em base64 (campo novo)
        roupa["foto_base64"] = gerar_imagem_base64(roupa.get("foto_uri"))

        resultado.append(roupa)

    return resultado 

def extrair_valor_por_chave_ia(texto: str, chave: str) -> str:
    if not texto or not chave: return ""
    chave_busca = chave if chave.endswith(':') else f"{chave}:"
    for linha in texto.split('\n'):
        linha_strip = linha.strip()
        if linha_strip.upper().startswith(chave_busca.upper()):
            return linha_strip.split(':', 1)[1].strip()
    return ""


# Listas de palavras-chave para identificar tecidos de extremos de temperatura
TECIDOS_PESADOS_FRIO = ['lã', 'tricô', 'pelúcia', 'veludo', 'moletom', 'couro grosso']
TECIDOS_LEVES_VERAO = ['linho', 'viscose leve', 'seda fina', 'laise']

def filtro_inteligente_de_roupas(roupas: list, temperatura: int) -> list:
    if not roupas:
        return []
    
    roupas_filtradas = []
    for item in roupas:
        tecido = item.get('tecido', '').lower()
        estacao = item.get("estacao_ideal", "qualquer").lower()

        if temperatura > 26 and tecido in TECIDOS_PESADOS_FRIO:
            continue 
        if temperatura < 15 and tecido in TECIDOS_LEVES_VERAO:
            continue  

        roupas_filtradas.append(item)

    print(f"→ Filtro inteligente finalizou com {len(roupas_filtradas)} peças.")
    return roupas_filtradas


# ------------------------------------------------------------
# Função Principal 
# ------------------------------------------------------------
def gerar_sugestao_de_look(
    usuario_id: int, genero: str, idade: int, biotipo: str, temperatura: int,
    local_evento: str, data_hora_evento: datetime, prompt_usuario: str,
    quer_ousadia: bool, openai_api_key: str, db
):
    closet_completo = obter_roupas_usuario(usuario_id, db)

    if not closet_completo:
        return {'erro': True, 'mensagem': "Você não tem roupas disponíveis para esta sugestão."}

    roupas_para_ia = filtro_inteligente_de_roupas(closet_completo, temperatura)
    if not roupas_para_ia:
        return {'erro': True, 'mensagem': "Nenhuma peça no seu closet parece adequada para a temperatura informada após os filtros."}

    pu = prompt_usuario.lower()
    contexto_identificado = "casual"
    if any(palavra in pu for palavra in ["trabalho", "escritório", "reunião", "formal"]):
        contexto_identificado = "trabalho"
    elif any(palavra in pu for palavra in ["festa", "balada", "evento social", "casamento"]):
        contexto_identificado = "social"

    regras = [
        "PRIORIDADE MÁXIMA: É PROIBIDO inventar roupas. Use SOMENTE as peças da lista 'ROUPAS DISPONÍVEIS'.",
        "O look deve ser completo, incluindo partes de cima, de baixo (ou peça única) e sapatos.",
        f"PRIORIDADE ALTA: Considere o tecido da peça. A temperatura é {temperatura}°C. Para calor, prefira tecidos como algodão e linho. Para frio, prefira lã e tricô."
    ]
    
    if contexto_identificado == "trabalho":
        regras.append("PRIORIDADE ALTA: A adequação profissional é mais importante que o conforto térmico.")
        regras.append("Para este contexto, NUNCA sugira sapatos abertos.")
    elif contexto_identificado == "social":
        regras.append("Para eventos sociais, sugira peças elegantes e NUNCA sugira sapatos abertos informais como chinelos.")

    if quer_ousadia:
        regras.append("O usuário pediu um look ousado e criativo.")
    else:
        regras.append("O usuário prefere um look mais clássico e seguro.")

    closet_formatado_para_ia = json.dumps(roupas_para_ia, indent=2, ensure_ascii=False)
    regras_formatadas = "\n- ".join(regras)
    
    print(roupas_para_ia)
    
    instrucoes_formato = """
    REGRAS DA RESPOSTA:
    1.  Sua resposta deve ser CURTA e DIRETA no formato: "Para esta ocasião, sugiro usar [peça 1], [peça 2] e [peça 3]."
    2.  Após a sugestão, inclua as linhas #IMAGEM_PROMPT e #PEÇAS, OBRIGATORIAMENTE.
        #IMAGEM_PROMPT: <descrição concisa em INGLÊS para a IA de imagem, ex: a mannequin wearing a red shirt, black pants, and brown shoes.>
        #PEÇAS: <IDs das peças, separados por vírgula, ex: 12,45,98>
    """
    prompt_final = f"""
    Sua tarefa é sugerir um look completo de forma curta e direta.
    INFORMAÇÕES: Ocasião: "{prompt_usuario}", Temperatura: {temperatura}°C, Horário do Evento: {data_hora_evento}, Local do Evento: {local_evento}
    REGRAS:
    - {regras_formatadas}
    ROUPAS DISPONÍVEIS: {closet_formatado_para_ia}
    Siga as regras de formatação da resposta.
    
    {instrucoes_formato}
    """

    client = openai.OpenAI(api_key=openai_api_key)
    try:
        response = client.chat.completions.create(model="gpt-4o", messages=[{"role": "user", "content": prompt_final}], temperature=0.7)
        sugestao_texto_completo = response.choices[0].message.content.strip() if response.choices else ""
    except Exception as e:
        return {'erro': True, 'mensagem': f"Erro ao contatar a IA: {e}"}

    if not sugestao_texto_completo:
        return {'erro': True, 'mensagem': "A IA não retornou uma sugestão."}

    prompt_para_imagem = extrair_valor_por_chave_ia(sugestao_texto_completo, '#IMAGEM_PROMPT')
    if not prompt_para_imagem:
        return {'erro': False, 'mensagem': "Sugestão criada, mas a IA não forneceu uma descrição para a imagem.", 'sugestao_texto': sugestao_texto_completo, 'imagem_base64': None}

    prompt_imagem_final = f"3D fashion avatar, minimalist gray mannequin with a {biotipo} and {genero} body shape, faceless and hairless, against a pure white background. Full body shot, studio lighting. Wearing this exact outfit: {prompt_para_imagem}."
    
    imagem_base64 = None
    try:
        image_response = client.images.generate(model="dall-e-3", prompt=prompt_imagem_final, n=1, size="1024x1024")
        image_url = image_response.data[0].url if image_response.data else None
        imagem_base64 = gerar_imagem_base64(image_url)
    except Exception as e:
        print(f"Erro ao gerar a imagem com DALL-E: {e}")
        return {'erro': False, 'mensagem': "Sugestão criada, mas erro ao gerar a imagem.", 'sugestao_texto': sugestao_texto_completo, 'imagem_base64': None}
        
    return {
        'erro': False,
        'mensagem': "Look gerado com sucesso!",
        'sugestao_texto': sugestao_texto_completo,
        'imagem_base64': imagem_base64
    }
    
# ------------------------------------------------------------
# Função de Análise de Imagem
# ------------------------------------------------------------
def _as_data_url(img_b64: str, mime: str = "image/jpeg") -> str:
    s = (img_b64 or "").strip()
    return s if s.lower().startswith("data:image/") else f"data:{mime};base64,{s}"

def analisar_roupa_por_base64(imagem_base64: str, openai_api_key: str) -> dict:
    api_key = openai_api_key
    if not api_key: return {"ok": False, "erro": "OPENAI_API_KEY não configurada."}
    if not imagem_base64 or not isinstance(imagem_base64, str): return {"ok": False, "erro": "imagem_base64 obrigatória."}
    
    data_url = _as_data_url(imagem_base64)

    prompt = (
        "Analise a peça de roupa na imagem e responda SOMENTE com um objeto JSON. "
        "Os campos devem ser EXATAMENTE estes: "
        "'nome', 'categoria', 'subtipo', 'cor', 'contextos', 'tecido', 'estacao_ideal', 'ocasiao_especifica', 'genero_uso', 'faixa_etaria_uso', 'marca', 'detalhes'.\n"
        "REGRAS IMPORTANTES:\n"
        "- Para 'cor', retorne uma LISTA de strings com as cores principais (ex: [\"Preto\", \"Branco\"]).\n"
        "- Para 'contextos', retorne uma LISTA de strings com os contextos de uso (ex: [\"Trabalho\", \"Casual\"]).\n"
        "- Para 'detalhes', descreva a peça (mangas, gola, estampa, etc.).\n"
        "- NENHUM campo pode ser nulo. Se não souber uma informação, preencha com um valor padrão (ex: 'Não identificado' para texto, ou uma lista vazia [] para listas)."
    )

    payload = {
        "model": "gpt-4o",
        "messages": [{"role": "user", "content": [{"type": "text", "text": prompt}, {"type": "image_url", "image_url": {"url": data_url}}]}],
        "max_tokens": 800,
        "response_format": {"type": "json_object"},
    }
    headers = {"Content-Type": "application/json", "Authorization": f"Bearer {api_key}"}
    
    try:
        r = requests.post("https://api.openai.com/v1/chat/completions", headers=headers, json=payload, timeout=60)
        r.raise_for_status()
        content = r.json()["choices"][0]["message"]["content"]
        
        try:
            obj_ia = json.loads(content)
        except json.JSONDecodeError:
            match = re.search(r"\{.*\}", content, flags=re.S)
            if not match: return {"ok": False, "erro": "A resposta da IA não continha um JSON válido."}
            obj_ia = json.loads(match.group(0))
        
        campos_tabela = [
            'nome', 'categoria', 'subtipo', 'cor', 'contextos', 'tecido', 'estacao_ideal', 
            'ocasiao_especifica', 'genero_uso', 'faixa_etaria_uso', 'marca', 'detalhes'
        ]
        
        atributos_finais = {}

        for campo in campos_tabela:
            valor = obj_ia.get(campo)
            
            if campo in ['cor', 'contextos']:
                if isinstance(valor, list):
                    atributos_finais[campo] = valor
                else:
                    atributos_finais[campo] = [] 
                continue

            if valor is None or (isinstance(valor, str) and not valor.strip()):
                atributos_finais[campo] = 'Não especificado'
            else:
                atributos_finais[campo] = valor
        
        return {"ok": True, "atributos": atributos_finais}

    except requests.exceptions.RequestException as e:
        return {"ok": False, "erro": f"Erro na requisição à OpenAI: {e}"}
    except Exception as e:
        return {"ok": False, "erro": f"Erro inesperado: {e}"}
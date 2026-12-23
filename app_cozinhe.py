from inspect import signature
from datetime import date, datetime, timedelta
from urllib.parse import quote
from zoneinfo import ZoneInfo

import streamlit as st

from importlib import reload

import catalogo
import despensa

# Na atualização sem reinício, o Streamlit pode manter a busca antiga em memória.
# Recarregar só nessa transição, respeitando a ordem das dependências.
if not hasattr(catalogo, "cozinha"):
    reload(despensa)
    reload(catalogo)

import banco
import contas
from despensa import pedido_chatgpt
from despensa import (
    LOCAIS,
    UNIDADES,
    chave,
    dias,
    exportar,
    importar,
    incluir,
    limpar,
    lote,
    planejar,
    quantidade,
    situacao,
)
from catalogo import CATALOGO, CATEGORIAS, pesquisar

st.set_page_config(page_title="Cozinhe • Minha cozinha", page_icon=":material/skillet:")
s = st.session_state
hoje = datetime.now(ZoneInfo("America/Campo_Grande")).date()


def data(i):
    return date.fromisoformat(i["validade"])


def aviso():
    if "aviso" in s:
        st.toast(s.pop("aviso"))


def entrar(casa, registro):
    s.clear()
    s.casa = casa
    s.versao, s.dados = registro
    st.rerun()


def gravar(mensagem):
    if s.casa == "demo" or banco.salvar(s.casa, s.versao, s.dados):
        s.versao += 1
    else:
        s.aviso = "Outra pessoa alterou a despensa. Confira os dados e tente novamente."
        recarregar()
    s.aviso = mensagem
    st.rerun()


def recarregar():
    registro = banco.ler(s.casa)
    if registro is None:
        s.clear()
        s.aviso = "Despensa indisponível. Crie outra e restaure seu backup."
    else:
        s.versao, s.dados = registro
    st.rerun()


def google_disponivel():
    try:
        auth = st.secrets.get("auth", {})
    except FileNotFoundError:
        return False
    return bool(
        auth.get("cookie_secret")
        and auth.get("redirect_uri")
        and auth.get("google", {}).get("client_id")
        and auth["google"].get("client_secret")
    )


def abrir_conta(usuario, casa=None, via_google=False):
    lista = contas.casas(usuario)
    if not lista:
        st.error("Conta indisponível. Entre novamente.")
        st.stop()
    casa = casa or next(reversed(lista))
    s.clear()
    s.usuario = usuario
    s.via_google = via_google
    s.casa = casa
    s.versao, s.dados = banco.ler(casa)
    st.rerun()


def inicio():
    st.title("Cozinhe")
    st.subheader("Sua despensa, suas receitas")
    if google_disponivel():
        if st.user.is_logged_in:
            abrir_conta(contas.google(st.user.sub), via_google=True)
        if st.button("Continuar com Google"):
            st.login("google")
    with st.container(border=True):
        modo = st.radio(
            "Acesso",
            ["Entrar", "Criar conta"],
            horizontal=True,
            label_visibility="collapsed",
        )
        cadastro = modo == "Criar conta"
        with st.form(modo, clear_on_submit=True):
            email = st.text_input("E-mail", max_chars=254)
            senha = st.text_input("Senha", type="password", max_chars=128)
            if cadastro:
                confirmar = st.text_input(
                    "Confirmar senha", type="password", max_chars=128
                )
                st.caption(
                    "Use 12 a 128 caracteres e uma senha exclusiva. O e-mail serve como identificador, sem verificação ou recuperação por e-mail."
                )
            if st.form_submit_button(modo, type="primary"):
                try:
                    if cadastro and senha != confirmar:
                        raise ValueError("As senhas precisam ser iguais.")
                    abrir_conta(contas.autenticar(email, senha, cadastro))
                except ValueError as erro:
                    st.error(str(erro))
        st.caption(
            "Tem um convite ou código antigo? Crie sua conta e abra Minha casa para vinculá-lo."
        )
        if st.button("Explorar com exemplos", icon=":material/skillet:"):
            exemplo = [
                lote(n, q, u, hoje + timedelta(days=d), l)
                for n, q, u, d, l in [
                    ("Ovo", 6, "un", 5, "Geladeira"),
                    ("Tomate", 3, "un", 1, "Geladeira"),
                    ("Azeite", 0.5, "L", 100, "Armário"),
                    ("Banana", 2, "un", 0, "Armário"),
                    ("Aveia", 200, "g", 25, "Armário"),
                    ("Leite", 1, "L", -1, "Geladeira"),
                ]
            ]
            entrar("demo", (0, {"itens": exemplo, "compras": {}}))
    st.caption(
        "Versão de teste • Dados no servidor local. Faça backups em Excel, pois uma reinicialização da hospedagem pode apagar os dados."
    )


def compartilhar():
    with st.expander("Minha casa • Despensas e convites"):
        lista = contas.casas(s.usuario)
        for j, (casa, dono) in enumerate(lista.items(), 1):
            nome = f"Despensa {j} · " + ("Responsável" if dono else "Convidado")
            if casa == s.casa:
                st.text(nome + " • Atual")
            elif st.button("Abrir " + nome, key=f"casa{j}"):
                abrir_conta(s.usuario, casa, s.via_google)
        if lista.get(s.casa):
            st.caption(
                "O convidado poderá ver e alterar o estoque e as compras. Cada convite vale 24 horas e só pode ser usado uma vez. Gerar outro cancela o anterior."
            )
            if st.button("Gerar convite"):
                s.convite = contas.convidar(s.usuario, s.casa)
            if s.get("convite"):
                st.code(s.convite, language=None)
            if st.button("Cancelar convite pendente"):
                contas.convidar(s.usuario, s.casa, True)
                s.pop("convite", None)
                st.rerun()
        with st.form("vincular", clear_on_submit=True):
            tipo = st.radio("Vincular outra despensa", ["Convite", "Código antigo"])
            st.caption(
                "O primeiro a vincular o código antigo assume a despensa. Depois, os demais entram por convite. O estoque precisa ainda existir no servidor."
            )
            codigo = st.text_input("Código recebido", type="password", max_chars=128)
            if st.form_submit_button("Vincular despensa"):
                try:
                    casa = contas.vincular(s.usuario, codigo, tipo == "Código antigo")
                    abrir_conta(s.usuario, casa, s.via_google)
                except ValueError as erro:
                    st.error(str(erro))


def consulta():
    disponiveis = sorted({i["nome"] for i in itens if dias(i, hoje) >= 0})
    if not disponiveis:
        st.info("Cadastre produtos dentro da validade para consultar receitas.")
        return
    fontes = st.radio("Onde pesquisar?", ["ChatGPT", "Google"], horizontal=True)
    sel = st.multiselect(
        "Ingredientes",
        disponiveis,
        default=disponiveis,
        key="ingredientes" + str(s.versao),
    )
    if not sel:
        st.info("Escolha ao menos um ingrediente.")
        return
    if fontes == "Google":
        st.link_button(
            "Pesquisar no Google",
            "https://www.google.com/search?q=" + quote("receita com " + ", ".join(sel)),
        )
        return
    a, b = st.columns(2)
    pessoas = a.number_input("Pessoas", 1, 20, 2)
    minutos = b.selectbox("Tempo máximo (min)", [15, 20, 30, 45, 60, 90], index=2)
    objetivo = st.selectbox(
        "Preferência",
        [
            "Usar só o que tenho",
            "Gastar pouco",
            "Preparar um almoço",
            "Preparar um jantar",
            "Fazer um lanche",
        ],
    )
    pedido = pedido_chatgpt(
        [i for i in itens if i["nome"] in sel], hoje, pessoas, minutos, objetivo
    )
    st.write(
        "Confira o pedido e copie o texto ou baixe o arquivo. Abra o ChatGPT na sua conta, cole o texto ou anexe o arquivo e envie."
    )
    st.code(pedido, language=None, wrap_lines=True)
    st.download_button(
        "Baixar pedido com estoque",
        pedido.encode(),
        "Cozinhe_receitas.txt",
        "text/plain",
    )
    st.link_button("Abrir ChatGPT", "https://chatgpt.com/")
    st.caption(
        "A resposta aparece no ChatGPT. O Cozinhe não envia o arquivo automaticamente nem acessa sua conta."
    )


def formulario(i=None):
    atual = i or {}
    with st.form("produto" + str(atual.get("id")) + str(s.versao)):
        nome = st.text_input(
            "Produto", atual.get("nome", ""), max_chars=80, placeholder="Ex.: Tomate"
        )
        a, b = st.columns(2)
        qtd = a.number_input(
            "Quantidade",
            min_value=0.0,
            value=atual.get("qtd", 1.0),
            step=1.0,
            format="%.3f",
        )
        un = b.selectbox(
            "Unidade", UNIDADES, index=UNIDADES.index(atual.get("unidade", "un"))
        )
        local = a.selectbox(
            "Local", LOCAIS, index=LOCAIS.index(atual.get("local", "Geladeira"))
        )
        val = b.date_input("Validade", data(i) if i else hoje, format="DD/MM/YYYY")
        if st.form_submit_button(
            "Salvar alterações" if i else "Adicionar produto", type="primary"
        ):
            try:
                novo = lote(nome, qtd, un, val, local, atual.get("id"))
                s.dados["itens"] = incluir(itens, novo)
            except ValueError as erro:
                st.error(str(erro))
            else:
                gravar("Produto salvo.")


def adicionar_compra(nomes):
    existentes = {chave(k) for k in compras}
    for nome in nomes:
        if chave(nome) not in existentes:
            compras[nome] = False
        else:
            for k in compras:
                if chave(k) == chave(nome):
                    compras[k] = False
    gravar("Lista de compras atualizada.")


def estoque():
    with st.expander(
        "Adicionar produto", expanded=not itens, icon=":material/add_circle:"
    ):
        formulario()
    if not itens:
        st.info("Cadastre seu primeiro produto ou importe uma planilha em Backup.")
        return
    a, b = st.columns(2)
    busca = chave(a.text_input("Buscar", placeholder="Nome do produto"))
    local = b.selectbox("Onde está?", ["Todos os locais", *LOCAIS])
    filtro = st.radio("Validade", ["Todos", "Até 7 dias", "Vencidos"], horizontal=True)
    visiveis = []
    for i in sorted(itens, key=lambda x: x["validade"]):
        n = dias(i, hoje)
        if busca not in chave(i["nome"]) or local not in (
            "Todos os locais",
            i["local"],
        ):
            continue
        if (filtro == "Até 7 dias" and not 0 <= n <= 7) or (
            filtro == "Vencidos" and n >= 0
        ):
            continue
        visiveis.append(i)
        with st.container(border=True):
            a, b = st.columns([2, 1])
            a.text(i["nome"])
            a.caption(
                f"{quantidade(i['qtd'], i['unidade'])} • {i['local']} • {data(i):%d/%m/%Y}"
            )
            b.badge(
                situacao(n), color="red" if n < 0 else "orange" if n <= 7 else "green"
            )
            if b.button("Gerenciar", key="gerir" + i["id"]):
                s.selecao = i["id"]
                st.rerun()
            # Apenas o lote selecionado cria widgets de edição, mesmo em estoques grandes.
            if s.get("selecao") == i["id"]:
                formulario(i)
                uid = i["id"]
                if st.button("Colocar na lista de compras", key="lista" + uid):
                    adicionar_compra([i["nome"]])
                if st.checkbox(
                    "Confirmar retirada do lote inteiro", key="conf" + uid
                ) and st.button("Retirar lote", key="del" + uid):
                    itens.remove(i)
                    gravar("Lote retirado.")
                if st.button("Fechar", key="fechar" + uid):
                    del s.selecao
                    st.rerun()
    if not visiveis:
        st.info("Nenhum produto corresponde aos filtros.")


def receitas():
    st.subheader("O que cozinhar hoje?")

    origem = st.radio(
        "Receitas",
        ["Catálogo", "Consultar ChatGPT ou Google"],
        horizontal=True,
        label_visibility="collapsed",
    )
    if origem != "Catálogo":
        consulta()
        return
    st.caption(
        "2 porções • Tempos estimados. Produtos vencidos ficam de fora. Água e temperos básicos não entram na conta. Use os nomes e unidades indicados."
    )
    busca = st.text_input(
        "Buscar no catálogo",
        placeholder="Ex.: estrogonofe de frango ou bolo de cenoura",
    )
    a, b = st.columns(2)
    categoria = a.selectbox("Categoria", ["Todas", *CATEGORIAS])
    tempos = {
        "Sem limite": 999,
        "Até 15 min": 15,
        "Até 20 min": 20,
        "Até 30 min": 30,
        "Até 45 min": 45,
        "Até 1 hora": 60,
    }
    limite = b.selectbox("Tempo de preparo", list(tempos))
    apenas = st.checkbox("Só receitas com tudo disponível")
    with st.expander("Mais filtros • Compras e preferências"):
        limite_faltas = st.selectbox(
            "Ingredientes que faltam",
            ["Sem limite", "Falta no máximo 1", "Faltam no máximo 2"],
            disabled=apenas,
        )
        max_faltas = (
            None if apenas or limite_faltas == "Sem limite" else int(limite_faltas[-1])
        )
        poucos = st.toggle("Até 4 ingredientes")
        excluir = st.text_input(
            "Excluir ingredientes", placeholder="Ex.: cebola, cogumelo"
        )
        st.caption(
            "Separe por vírgulas. O filtro considera os nomes listados e não verifica a composição dos produtos ou alérgenos."
        )
    ordem = st.selectbox("Ordenar por", ["Despensa", "Mais rápidas", "A a Z"])
    if ordem == "Despensa":
        st.caption(
            "Primeiro as receitas com maior proporção de ingredientes disponíveis. Em caso de empate, priorizamos os alimentos que vencem em até 7 dias."
        )
    resultados = pesquisar(
        itens,
        hoje,
        busca,
        categoria,
        tempos[limite],
        apenas,
        ordem,
        max_faltas,
        excluir,
        poucos,
    )
    total = len(resultados)
    st.write(f"**{total} de {len(CATALOGO)} receitas**")
    if not resultados:
        st.info(
            "Nenhuma receita com esses filtros. Experimente ampliar o tempo ou conferir outras categorias."
        )
        return
    por_pagina = 8
    paginas = (total + por_pagina - 1) // por_pagina
    filtros = (
        busca,
        categoria,
        limite,
        apenas,
        ordem,
        max_faltas,
        excluir,
        poucos,
        s.versao,
    )
    if s.get("ultimos_filtros") != filtros:
        s.ultimos_filtros = filtros
        s.pagina_receitas = 1
    if paginas > 1:
        pagina = st.number_input(
            f"Página de 1 a {paginas}",
            min_value=1,
            max_value=paginas,
            step=1,
            key="pagina_receitas",
        )
    else:
        pagina = 1
    inicio = (pagina - 1) * por_pagina
    for receita in resultados[inicio : inicio + por_pagina]:
        titulo, tempo, ingredientes, modo = receita[:4]
        resto, faltas, usados = planejar(itens, ingredientes, hoje)
        with st.container(border=True):
            st.caption("  ·  ".join(receita.categorias))
            st.subheader(titulo)
            st.caption(
                f"{tempo} min • {len(ingredientes) - len(faltas)} de {len(ingredientes)} ingredientes completos"
            )
            st.write(
                " · ".join(f"{n} ({quantidade(q, u)})" for n, q, u in ingredientes)
            )
            with st.expander("Modo de preparo"):
                st.markdown(modo)
            if faltas:
                lista = [f"{n} — {quantidade(q, u)}" for n, q, u in faltas]
                st.write("Falta comprar: " + ", ".join(lista))
                if st.button("Adicionar faltantes à lista", key="comprar" + titulo):
                    adicionar_compra(lista)
            else:
                st.success("Você tem todos os ingredientes.")
                if st.checkbox(
                    "Preparar e conferir a baixa", key=titulo + str(s.versao)
                ):
                    for i, q, u in usados:
                        st.text(
                            f"{i['nome']} • {quantidade(q, u)} • {i['local']} • {data(i):%d/%m/%Y}"
                        )
                    if st.button("Confirmar consumo", key="usar" + titulo):
                        s.dados["itens"] = resto
                        gravar("Ingredientes descontados da despensa.")


def lista_compras():
    with st.form("compra", clear_on_submit=True):
        nome = st.text_input("O que precisa comprar?", max_chars=80)
        if st.form_submit_button("Adicionar à lista"):
            try:
                adicionar_compra([limpar(nome)])
            except ValueError as erro:
                st.error(str(erro))
    if not compras:
        st.info(
            "Sua lista está vazia. Você também pode adicionar ingredientes pelas receitas."
        )
        return
    for j, (nome, feito) in enumerate(compras.items()):
        a, b = st.columns([5, 1])
        valor = a.checkbox("Comprado", feito, key=f"feito-{j}-{s.versao}")
        a.text(nome)
        if valor != feito:
            compras[nome] = valor
            gravar("Lista atualizada.")
        if b.button("Remover", key=f"remover-{j}"):
            del compras[nome]
            gravar("Item removido.")
    st.caption(
        "Marcar como comprado não altera o estoque. Cadastre a validade na despensa."
    )
    st.download_button(
        "Baixar lista", "\n".join(n for n, v in compras.items() if not v), "compras.txt"
    )


def backup():
    st.warning(
        "O banco fica no servidor e pode ser perdido na reimplantação. Guarde uma cópia após as alterações."
    )
    st.download_button(
        "Baixar estoque e compras", exportar(s.dados), f"cozinhe-{hoje}.xlsx"
    )
    st.caption(
        "Aceita também a planilha original. Nesse caso, os produtos entram em unidades no Armário, sem lista de compras."
    )
    arquivo = st.file_uploader(
        "Restaurar Excel", type=["xlsx"], key=f"arquivo-{s.versao}"
    )
    if arquivo:
        if arquivo.size > 2_000_000:
            st.error("Tamanho máximo de 2 MB.")
            return
        try:
            arquivo.seek(0)
            dados = importar(arquivo)
        except ValueError as erro:
            st.error(str(erro))
            return
        except Exception:
            st.error(
                "Não foi possível ler o arquivo. Confira se é uma planilha Excel válida."
            )
            return
        st.write(f"{len(dados['itens'])} lotes e {len(dados['compras'])} compras.")
        if st.checkbox(
            "Substituir todo o estoque e a lista atuais", key=f"ok-{arquivo.file_id}"
        ):
            if st.button("Restaurar backup"):
                s.dados = dados
                gravar("Backup restaurado.")


aviso()
if "casa" not in s:
    inicio()
    st.stop()

if s.casa != "demo" and ("usuario" not in s or s.casa not in contas.casas(s.usuario)):
    s.clear()
    st.rerun()
itens, compras = s.dados["itens"], s.dados["compras"]
a, b = st.columns([3, 1])
a.title("Cozinhe")
if b.button("Sair"):
    google = s.get("via_google", False)
    s.clear()
    if google:
        st.logout()
    st.rerun()
paginas = {
    "Despensa": estoque,
    "Receitas": receitas,
    "Compras": lista_compras,
    "Backup": backup,
}
# O estilo fica restrito à navegação para preservar os demais controles.
st.html("""
<style>
.st-key-navegacao [role="radiogroup"] {
    display: grid !important;
    grid-template-columns: repeat(4, minmax(0, 1fr));
    gap: 10px;
    width: 100%;
    max-width: none;
    overflow: visible;
    border: none;
    background: transparent;
}
.st-key-navegacao [role="radiogroup"] button[role="radio"] {
    width: 100%;
    min-width: 0;
    min-height: 56px;
    margin: 0;
    padding: 10px 4px;
    border: 1.5px solid #76aa93 !important;
    border-radius: 12px !important;
    background: #e5f5ec;
    color: #104d38;
    box-shadow: 0 2px 3px #153c2712;
    gap: 7px;
}
.st-key-navegacao [role="radio"] p {font-size: 1.05rem; font-weight: 700; color: inherit !important;}
.st-key-navegacao [role="radio"][aria-checked="false"]:hover {background: #cdebdc; border-color: #126744;}
.st-key-navegacao [role="radiogroup"] button[aria-checked="true"] {
    background: #086446 !important;
    color: white !important;
    border-color: #064f38 !important;
    box-shadow: 0 3px 6px #07442b30;
}
.st-key-navegacao [role="radio"]:focus-visible {outline: 3px solid #c67403; outline-offset: 2px;}
@media (max-width: 660px) {
    .st-key-navegacao [role="radiogroup"] {grid-template-columns: repeat(2, minmax(0, 1fr));gap:8px;}
    .st-key-navegacao [role="radio"] p {font-size: 1rem;}
}
</style>
""")
icones = {"Despensa": "kitchen", "Receitas": "menu_book", "Compras": "shopping_cart", "Backup": "cloud_download"}

opcoes_menu = {k: v for k, v in {"width": "stretch", "required": True}.items()
               if k in signature(st.segmented_control).parameters}
with st.container(key="navegacao"):
    pagina = st.segmented_control(
        "Menu", list(paginas), default="Despensa", label_visibility="collapsed",
        format_func=lambda nome: f":material/{icones[nome]}: {nome}",
        **opcoes_menu,
    )
if s.casa == "demo":
    st.info("Demonstração • Ao sair, os exemplos serão descartados.")
else:
    compartilhar()
    if st.button("Atualizar dados da casa", icon=":material/refresh:"):
        recarregar()
    st.caption(
        "Baixe backups regularmente. Contas e estoques podem ser perdidos se o servidor for recriado."
    )
a, b, c = st.columns(3)
a.metric("Lotes", len(itens))
b.metric("Vencem em até 7 dias", sum(0 <= dias(i, hoje) <= 7 for i in itens))
c.metric("Vencidos", sum(dias(i, hoje) < 0 for i in itens))
paginas[pagina or "Despensa"]()

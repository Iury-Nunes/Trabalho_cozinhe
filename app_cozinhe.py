from datetime import date, datetime, timedelta
from urllib.parse import quote
from zoneinfo import ZoneInfo

import streamlit as st

import banco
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
from receitas import RECEITAS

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


def inicio():
    st.title("Cozinhe")
    st.subheader("O que dá para fazer com o que você tem?")
    st.write(
        "Organize a despensa, aproveite os alimentos que vencem primeiro e descubra receitas para dois."
    )
    with st.container(border=True):
        if "codigo_novo" in s:
            st.warning(
                "Guarde este código. Quem tiver acesso a ele pode ver e alterar sua despensa. Não há recuperação de código."
            )
            st.code(s.codigo_novo, language=None)
            if st.button("Guardei o código • Abrir despensa", type="primary"):
                casa = banco.identificar(s.codigo_novo)
                entrar(casa, banco.ler(casa))
            return
        with st.form("entrar"):
            codigo = st.text_input("Código da casa", type="password")
            if st.form_submit_button("Entrar", type="primary"):
                casa = banco.identificar(codigo)
                registro = banco.ler(casa)
                if registro:
                    entrar(casa, registro)
                st.error("Código não encontrado. Confira e tente novamente.")
        a, b = st.columns(2)
        if a.button(
            "Criar minha despensa", icon=":material/add_home:", use_container_width=True
        ):
            s.codigo_novo = banco.criar()
            st.rerun()
        if b.button(
            "Explorar com exemplos", icon=":material/skillet:", use_container_width=True
        ):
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
    st.caption(
        "Para duas pessoas • Vencidos ficam de fora. Use os nomes e unidades indicados. Água e temperos básicos não entram na conta."
    )
    apenas = st.checkbox("Só receitas com tudo disponível")
    planos = []
    for titulo, tempo, ingredientes, modo in RECEITAS:
        resto, faltas, usados = planejar(itens, ingredientes, hoje)
        urgentes = sum(dias(i, hoje) <= 7 for i, _, _ in usados)
        planos.append(
            (
                len(faltas),
                -urgentes,
                titulo,
                tempo,
                ingredientes,
                modo,
                resto,
                faltas,
                usados,
            )
        )
    if apenas and all(p[0] for p in planos):
        st.info("Ainda faltam ingredientes. Desmarque o filtro para ver o que comprar.")
    for _, _, titulo, tempo, ingredientes, modo, resto, faltas, usados in sorted(
        planos
    ):
        if apenas and faltas:
            continue
        with st.container(border=True):
            st.subheader(titulo)
            st.caption(
                f"{tempo} min • {len(ingredientes) - len(faltas)} de {len(ingredientes)} ingredientes completos"
            )
            st.write(
                " · ".join(f"{n} ({quantidade(q, u)})" for n, q, u in ingredientes)
            )
            with st.expander("Modo de preparo"):
                st.write(modo)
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
    opcoes = sorted({i["nome"] for i in itens if dias(i, hoje) >= 0})
    sel = st.multiselect("Pesquisar outras receitas com", opcoes)
    if sel:
        st.link_button(
            "Pesquisar no Google",
            "https://www.google.com/search?q=" + quote("receita com " + ", ".join(sel)),
        )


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

itens, compras = s.dados["itens"], s.dados["compras"]
a, b = st.columns([3, 1])
a.title("Cozinhe")
if b.button("Sair"):
    s.clear()
    st.rerun()
if s.casa == "demo":
    st.info("Demonstração • Ao sair, os exemplos serão descartados.")
else:
    if st.button("Atualizar dados da casa", icon=":material/refresh:"):
        recarregar()
    st.caption(
        "Guarde o código da casa e baixe backups regularmente. O armazenamento local pode ser temporário."
    )
a, b, c = st.columns(3)
a.metric("Lotes", len(itens))
b.metric("Vencem em até 7 dias", sum(0 <= dias(i, hoje) <= 7 for i in itens))
c.metric("Vencidos", sum(dias(i, hoje) < 0 for i in itens))
paginas = {
    "Despensa": estoque,
    "Receitas": receitas,
    "Compras": lista_compras,
    "Backup": backup,
}
pagina = st.segmented_control(
    "Menu", list(paginas), default="Despensa", label_visibility="collapsed"
)
paginas[pagina or "Despensa"]()

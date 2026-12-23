from datetime import date, timedelta
from io import BytesIO
import os
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch

from openpyxl import Workbook
from streamlit.testing.v1 import AppTest
import banco
import contas
from despensa import exportar, importar, incluir, lote, planejar

HOJE = date(2026, 12, 23)


def leite(dia, qtd=1):
    return lote("Leite", qtd, "L", HOJE + timedelta(days=dia), "Geladeira")


class Regras(unittest.TestCase):
    def test_validacao(self):
        for nome, qtd in [(" ", 1), ("=A1", 1), ("Ovo", 0), ("Ovo", 0.5)]:
            with self.assertRaises(ValueError):
                lote(nome, qtd, "un", HOJE, "Geladeira")

    def test_lotes(self):
        itens = incluir([leite(0)], leite(1))
        incluir(itens, leite(0))
        self.assertEqual([i["qtd"] for i in itens], [2, 1])

    def test_validade_e_conversao(self):
        itens = [leite(3), leite(-1), leite(0, 0.1)]
        final, faltas, _ = planejar(itens, [("Leite", 400, "ml")], HOJE)
        self.assertEqual(faltas, [])
        self.assertEqual([i["qtd"] for i in final], [1, 0.7])
        self.assertEqual(itens[-1]["qtd"], 0.1)

    def test_faltantes(self):
        _, faltas, _ = planejar(
            [leite(-1), leite(0, 0.1)], [("Leite", 400, "ml")], HOJE
        )
        self.assertEqual(faltas, [("Leite", 300, "ml")])

    def test_excel(self):
        dados = {"itens": [leite(0)], "compras": {"Pão": True, "Ovo": False}}
        novo = importar(BytesIO(exportar(dados)))
        novo["itens"][0]["id"] = dados["itens"][0]["id"]
        self.assertEqual(dados, novo)

    def test_legado(self):
        livro = Workbook()
        livro.active.append(["nome", "valdade", "quantidade"])
        livro.active.append(["Ovo", HOJE, 5])
        arq = BytesIO()
        livro.save(arq)
        self.assertEqual(importar(arq)["itens"][0]["validade"], HOJE.isoformat())


class Aplicativo(unittest.TestCase):
    def setUp(self):
        pasta = TemporaryDirectory()
        self.addCleanup(pasta.cleanup)
        env = patch.dict(os.environ, COZINHE_DB=os.path.join(pasta.name, "teste.db"))
        env.start()
        self.addCleanup(env.stop)

    def test_isolamento_e_concorrencia(self):
        a, b = [banco.identificar(banco.criar()) for _ in range(2)]
        versao, dados = banco.ler(a)
        dados["itens"].append(leite(0))
        self.assertTrue(banco.salvar(a, versao, dados))
        self.assertFalse(banco.salvar(a, versao, {}))
        self.assertEqual(banco.ler(a)[1], dados)
        self.assertFalse(banco.ler(b)[1]["itens"])

    def cadastro(self, email):
        a = AppTest.from_file("app_cozinhe.py").run()
        a.radio[0].set_value("Criar conta").run()
        a.text_input[0].set_value(email)
        for campo in a.text_input[1:]:
            campo.set_value("somente-teste-123")
        botao(a, "Criar conta")
        return a

    def test_duas_sessoes(self):
        a = self.cadastro("primeira@example.org")
        next(i for i in a.text_input if i.label == "Produto").set_value("Ovo")
        botao(a, "Adicionar produto")
        self.assertEqual(a.metric[0].value, "1")
        botao(a, "Gerar convite")
        codigo = a.session_state["convite"]
        b = self.cadastro("outra@example.org")
        self.assertEqual(b.metric[0].value, "0")
        next(i for i in b.text_input if i.label == "Código recebido").set_value(codigo)
        botao(b, "Vincular despensa")
        self.assertEqual(b.metric[0].value, "1")
        self.assertFalse(any(i.label == "Gerar convite" for i in b.button))
        with self.assertRaises(ValueError):
            contas.vincular(b.session_state["usuario"], codigo)
        botao(b, "Sair")
        self.assertNotIn("dados", b.session_state)
        b.text_input[0].set_value("outra@example.org")
        b.text_input[1].set_value("somente-teste-123")
        botao(b, "Entrar")
        self.assertEqual(b.metric[0].value, "1")

    def test_antigo(self):
        codigo = banco.criar()
        a = contas.autenticar("p@example.org", "uma-senha-teste", True)
        self.assertEqual(contas.vincular(a, codigo, True), banco.identificar(codigo))
        with self.assertRaises(ValueError):
            contas.vincular("outro", codigo, True)

    def test_acesso(self):
        a = contas.autenticar("c@example.org", "uma-senha-teste", True)
        casa = next(iter(contas.casas(a)))
        with self.assertRaises(ValueError):
            contas.autenticar("c@example.org", "errada")
        with self.assertRaises(ValueError):
            contas.convidar("outro", casa)
        codigo = contas.convidar(a, casa)
        with patch("contas.time.time", return_value=9999999999):
            with self.assertRaises(ValueError):
                contas.vincular("outro", codigo)
        contas.convidar(a, casa, True)
        with self.assertRaises(ValueError):
            contas.vincular("outro", codigo)

    def test_consultas(self):
        a = AppTest.from_file("app_cozinhe.py").run()
        botao(a, "Explorar com exemplos")
        a.segmented_control[0].set_value("Receitas").run()
        a.radio[0].set_value("Consultar ChatGPT ou Google").run()
        self.assertNotIn("Leite", a.code[0].value)
        self.assertIn("Tomate", a.code[0].value)
        a.multiselect[0].set_value(["Ovo"]).run()
        self.assertNotIn("Tomate", a.code[0].value)
        a.radio[1].set_value("Google").run()
        self.assertFalse(a.exception)
        self.assertIn("Ovo", a.get("link_button")[0].proto.url)

    def test_editar_e_retirar(self):
        a = AppTest.from_file("app_cozinhe.py").run()
        botao(a, "Explorar com exemplos")
        botao(a, "Gerenciar")
        a.text_input[-1].set_value("Iogurte")
        botao(a, "Salvar alterações")
        self.assertIn("Iogurte", [i["nome"] for i in a.session_state["dados"]["itens"]])
        a.checkbox[0].check().run()
        botao(a, "Retirar lote")
        self.assertEqual(a.metric[0].value, "5")

    def test_receita_e_lista(self):
        a = AppTest.from_file("app_cozinhe.py").run()
        botao(a, "Explorar com exemplos")
        a.segmented_control[0].set_value("Receitas").run()
        a.checkbox[1].check().run()
        botao(a, "Confirmar consumo")
        self.assertEqual(a.session_state["versao"], 1)
        botao(a, "Adicionar faltantes à lista")
        a.segmented_control[0].set_value("Compras").run()
        a.checkbox[0].check().run()
        self.assertTrue(any(a.session_state["dados"]["compras"].values()))
        a.segmented_control[0].set_value("Backup").run()
        self.assertFalse(a.exception)


def botao(app, nome):
    next(b for b in app.button if b.label == nome).click().run()
    assert not app.exception


if __name__ == "__main__":
    unittest.main()

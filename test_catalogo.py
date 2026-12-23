from datetime import date, timedelta
from unittest import TestCase
from streamlit.testing.v1 import AppTest
from catalogo import CATALOGO, CATEGORIAS, pesquisar
from despensa import lote, planejar, normalizar

HOJE = date(2026, 12, 23)


class Biblioteca(TestCase):
    def test_integridade(self):
        self.assertGreaterEqual(len(CATALOGO), 1500)
        self.assertEqual(len({p.titulo for p in CATALOGO}), len(CATALOGO))
        self.assertEqual(
            len({frozenset(p.ingredientes) for p in CATALOGO}), len(CATALOGO)
        )
        for p in CATALOGO:
            self.assertGreater(p.minutos, 0)
            self.assertGreater(len(p.preparo), 60)
            self.assertEqual(
                len({normalizar(n) for n, _, _ in p.ingredientes}),
                len(p.ingredientes),
                p.titulo,
            )
            itens = [lote(n, q, u, HOJE, "Armário") for n, q, u in p.ingredientes]
            restante, faltas, _ = planejar(itens, p.ingredientes, HOJE)
            self.assertFalse(restante or faltas, p.titulo)

    def test_filtros(self):
        for tag in CATEGORIAS:
            pratos = pesquisar([], HOJE, categoria=tag)
            self.assertTrue(pratos)
            self.assertTrue(all(tag in p.categorias for p in pratos))
        self.assertEqual(
            pesquisar([], HOJE, "sopa paraguaia")[0].titulo, "Sopa paraguaia"
        )
        self.assertFalse(pesquisar([], HOJE, "sopa paraguaia", limite=20))
        self.assertTrue(pesquisar([], HOJE, "pao queijo mineiro"))

    def test_disponibilidade(self):
        itens = [
            lote(n, q, u, HOJE, "Geladeira")
            for n, q, u in [
                ("Ovos", 5, "un"),
                ("Tomates", 2, "un"),
                ("Azeite", 0.25, "L"),
                ("Aveia", 0.07, "kg"),
                ("Banana", 2, "un"),
            ]
        ]
        itens.append(lote("Leite", 1, "L", HOJE - timedelta(days=1), "Geladeira"))
        pratos = pesquisar(itens, HOJE, apenas=True)
        self.assertIn("Omelete de tomate", [p.titulo for p in pratos])
        self.assertEqual(
            set(pratos),
            {p for p in CATALOGO if not planejar(itens, p.ingredientes, HOJE)[1]},
        )

    def test_dia_a_dia(self):
        pratos = pesquisar([], HOJE, categoria="Cozinha do dia a dia")
        self.assertEqual(len(pratos), 70)
        self.assertEqual(
            pesquisar([], HOJE, "strogonoff de frango")[0].titulo,
            "Estrogonofe de frango",
        )
        self.assertEqual(normalizar("Queijo mussarela"), normalizar("Muçarela"))
        self.assertNotEqual(normalizar("Frango cozido"), normalizar("Peito de frango"))
        self.assertTrue(pesquisar([], HOJE, "bolo de cenoura"))

    def test_compras(self):
        itens = [lote("Ovos", 4, "un", HOJE, "Geladeira")]
        pratos = pesquisar(itens, HOJE, max_faltas=1, poucos=True)
        self.assertIn("Ovos mexidos cremosos", [p.titulo for p in pratos])
        for p in pratos:
            self.assertLessEqual(len(p.ingredientes), 4)
            self.assertLessEqual(len(planejar(itens, p.ingredientes, HOJE)[1]), 1)
        self.assertFalse(
            pesquisar(itens, HOJE, "ovos mexidos", excluir="cebola, manteiga")
        )
        self.assertFalse(pesquisar([], HOJE, "fritada de forno", max_faltas=1))

    def test_pagina(self):
        a = AppTest.from_file("app_cozinhe.py").run()
        next(i for i in a.button if i.label == "Explorar com exemplos").click().run()
        a.segmented_control[0].set_value("Receitas").run()
        self.assertFalse(a.exception)
        a.number_input[0].set_value(100).run()
        self.assertEqual(a.number_input[0].value, 100)
        a.selectbox[0].set_value("Regionais brasileiras").run()
        self.assertEqual(a.number_input[0].value, 1)
        a.text_input[0].set_value("sopa paraguaia").run()
        self.assertIn("Sopa paraguaia", [i.value for i in a.subheader])
        self.assertFalse(a.exception)

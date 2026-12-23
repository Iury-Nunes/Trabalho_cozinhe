# Cozinhe • Despensa doméstica

Projeto de faculdade em Python e Streamlit para acompanhar validades e escolher o que preparar. Versão piloto para uma casa, com demonstração independente e oito receitas para duas pessoas.

## Executar

Com Python 3.11 ou 3.12, na raiz do repositório, crie e ative um ambiente virtual e rode:

```sh
python -m pip install -r requirements.txt
python -m streamlit run app_cozinhe.py
```

Para executar os testes de regras, persistência e interface:

```sh
python -m unittest -v
```

## Teste em dois minutos

1. Selecione **Explorar com exemplos**. Os seis lotes são temporários e existem apenas na sua sessão.
2. Em **Receitas**, confira a omelete, abra a prévia de consumo e confirme. Os ovos, o azeite e o tomate serão descontados. O leite vencido não conta para a vitamina.
3. Adicione os ingredientes que faltam à lista. Em **Compras**, marque os que já comprou. Cadastre os produtos na despensa com a validade real.
4. Em **Backup**, baixe o Excel. Saia da demonstração para descartar os exemplos.

## Uso em casa

Crie uma despensa e guarde o código antes de abrir. Para compartilhar, digite o mesmo código no outro aparelho conectado à mesma instância. Ele concede acesso completo e não há recuperação. Use **Atualizar dados da casa** para consultar alterações de outra sessão. Se houver conflito, a gravação antiga será recusada e os dados recarregados.

Use nomes como Ovo, Tomate e Banana no singular. A comparação ignora acentos e maiúsculas. Convertemos kg em g e L em ml. Não inferimos peso por unidade. A receita usa primeiro os lotes que vencem antes, considerando a data de Campo Grande. Verifique as condições dos alimentos antes do preparo.

## Dados e implantação

O SQLite usa `cozinhe.sqlite3` por padrão. Configure `COZINHE_DB` para um caminho gravável em volume persistente. Use uma instância única. No servidor temporário do Streamlit, os dados podem desaparecer. Guarde backups fora da hospedagem.

**Antes de trocar a versão em produção**, preserve o arquivo original `estoque_produtos.xlsx` se disponível. A nova versão não importa automaticamente o estoque compartilhado. Em **Backup**, restaure a planilha em uma casa nova. A coluna antiga `valdade` é aceita. Se faltarem unidade e local, os padrões são un e Armário. A restauração substitui estoque e compras após confirmação. Use arquivos confiáveis com até 2 MB e 2.000 linhas por aba.

A versão é um piloto. Para abertura comercial, planeje autenticação individual, controle de participantes e revogação, limites de uso e armazenamento persistente com backups automáticos. Não há cobrança, IA ou notificações em segundo plano.

## Organização

- `app_cozinhe.py` contém as telas e a navegação.
- `despensa.py` contém validações, simulação de consumo e planilhas.
- `receitas.py` contém o catálogo local.
- `banco.py` controla a persistência por casa e as edições concorrentes.
- `test_cozinhe.py` usa dados temporários para não afetar o estoque real.

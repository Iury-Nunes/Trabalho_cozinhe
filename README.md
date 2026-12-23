# Cozinhe • Despensa doméstica

Projeto de faculdade em Python e Streamlit para acompanhar validades e escolher o que preparar. Versão piloto para uma casa, com demonstração independente e 1.500 opções para duas pessoas.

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

Escolha **Criar conta** e informe e-mail e senha exclusiva com pelo menos 12 caracteres. O e-mail funciona como identificador local. Ainda não há validação de titularidade nem recuperação por e-mail. Cada cadastro começa com uma despensa pessoal.

Em **Minha casa**, gere um convite válido por 24 horas para uma única utilização. Quem aceitar pode consultar e alterar estoque e compras. O convite seguinte invalida o anterior. Os membros podem alternar entre as despensas. Ao entrar, a última despensa vinculada abre primeiro. Use **Atualizar dados da casa** para carregar alterações de outro aparelho.

Na migração, selecione **Código antigo** em **Minha casa**. A primeira pessoa a informar o código assume a despensa, se o banco local foi preservado. Depois disso, use convites.

## Biblioteca local

O catálogo reúne 8 receitas originais, 12 regionais, 70 da cozinha do dia a dia e 1.410 variações de 47 preparos. Cada preparo é combinado com seis ingredientes principais e cinco complementos do seu grupo. Os tempos são estimativas. As combinações não foram todas testadas na cozinha.

Em **Receitas → Catálogo**, pesquise pelo nome ou ingrediente, escolha uma das 21 categorias e limite o tempo de preparo. A ordenação por despensa compara unidades e quantidades dos produtos dentro da validade. A simulação detalhada de consumo roda apenas para os oito resultados da página. Os testes conferem a baixa integral das 1.500 opções com os respectivos ingredientes.

Use **Mais filtros** para limitar o número de ingredientes em falta, buscar pratos de até quatro ingredientes ou excluir termos da lista. As exclusões não verificam alérgenos. O arquivo `cozinha.csv` guarda receitas individuais, com uma linha por prato e ingredientes no formato quantidade, unidade e nome.

## Consultar receitas sem API

Abra **Receitas → Consultar ChatGPT ou Google**. Confira os ingredientes válidos. No ChatGPT, copie o pedido ou baixe o TXT para anexá-lo manualmente em uma conversa. A resposta fica no ChatGPT. A busca no Google inclui apenas os nomes selecionados. O catálogo local continua funcionando independentemente desses serviços.

## Login Google opcional

A pesquisa no Google já funciona sem configuração. Para o login OIDC, instale a dependência opcional Authlib compatível com a versão do Streamlit e configure o cliente web no Google. Cadastre o endereço HTTPS do app terminado em /oauth2callback. Nas configurações privadas do Streamlit, informe redirect_uri e cookie_secret em [auth] e client_id, client_secret e server_metadata_url em [auth.google]. Use https://accounts.google.com/.well-known/openid-configuration como metadados. Nunca grave segredos no Git. O login Google é independente das contas locais. Faça backup antes de atualizar as dependências na hospedagem.

## Dados e implantação

O SQLite usa `cozinhe.sqlite3` por padrão. Configure `COZINHE_DB` para um caminho gravável em volume persistente. Use uma instância única. No servidor temporário do Streamlit, os dados podem desaparecer. Guarde backups fora da hospedagem.

**Antes de trocar a versão em produção**, preserve o arquivo original `estoque_produtos.xlsx` se disponível. A nova versão não importa automaticamente o estoque compartilhado. Em **Backup**, restaure a planilha em uma casa nova. A coluna antiga `valdade` é aceita. Se faltarem unidade e local, os padrões são un e Armário. A restauração substitui estoque e compras após confirmação. Use arquivos confiáveis com até 2 MB e 2.000 linhas por aba.

A versão é um piloto. Para abertura comercial, planeje verificação de e-mail, recuperação de senha, controle de participantes e revogação, limites de uso e armazenamento persistente com backups automáticos. Não há cobrança, IA ou notificações em segundo plano.

## Organização

- `app_cozinhe.py` contém as telas e a navegação.
- `despensa.py` contém validações, simulação de consumo e planilhas.
- `receitas.py` contém as oito receitas originais.
- `catalogo.py` reúne os preparos, as variações, pratos regionais e a busca.
- `contas.py` administra usuários, vínculo e convites.
- `banco.py` controla a persistência por casa e as edições concorrentes.
- `test_cozinhe.py` usa dados temporários para não afetar o estoque real.

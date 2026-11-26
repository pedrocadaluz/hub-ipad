# Cota do Antigravity

O adaptador consulta o comando oficial `agy -p /usage --output-format json` em um subprocesso local, sem shell. A leitura roda em thread própria, com timeout de 90 segundos, e atualiza no máximo a cada 10 minutos. O Hub não acessa banco privado da IDE, cookies ou credenciais.

A resposta `command.data.groups` é convertida em grupos `Modelos Gemini` e `Modelos Claude e GPT`; o consumo é calculado a partir de `remaining_fraction`. Um horário de reset igual a `1970-01-01T00:00:00Z` é devolvido como `null`. Se o comando não existir, falhar ou não trouxer limites válidos, o provedor fica `sem_dados`.

Fontes oficiais consultadas em 2026-11-26:
- https://antigravity.google/docs/plans
- https://antigravity.google/docs/faq
- https://antigravity.google/docs/ide/overview

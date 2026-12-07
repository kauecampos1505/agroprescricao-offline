# Política de Segurança — AgroPrescrição Offline

## Versões suportadas

| Versão | Suporte |
|---|---|
| 0.1.x (main) | ✅ Suportada |

## Como reportar uma vulnerabilidade

Se você encontrou uma vulnerabilidade de segurança, **não abra uma issue pública**. Envie um e-mail para **kauecampos1505@gmail.com** com:

- Descrição da vulnerabilidade e impacto estimado.
- Passos para reproduzir (se possível, com um exemplo mínimo).
- Versão afetada.

Você receberá uma resposta em até 7 dias. Após a correção, o problema será divulgado de forma responsável, com crédito a quem reportou (se desejar).

## Escopo e observações

- O projeto **não armazena credenciais**: as credenciais do Copernicus Data Space são informadas por variáveis de ambiente (`COPERNICUS_USER` e `COPERNICUS_PASSWORD`) e nunca devem ser commitadas. Nunca inclua senhas, tokens ou chaves em issues, PRs ou arquivos.
- O web app roda **apenas localmente** (`127.0.0.1` por padrão). Não exponha o serviço diretamente à internet sem autenticação e HTTPS.
- Os arquivos de missão (MAVLink/DJI) controlam um drone real: revise sempre os waypoints, a altitude e a área de voo antes de executar uma missão, e respeite a legislação aeronáutica (ANAC/DECEA) e as regras do fabricante do drone.

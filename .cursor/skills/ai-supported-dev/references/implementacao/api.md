# implement_api

Implemente o contrato de endpoint recebido no padrão Python 3/FastAPI do projeto: routers e modelos Pydantic para o contrato, e autorização por dependência no servidor. Use a versão e as bibliotecas existentes, salvo mudança solicitada na task. Quando o plano exigir preservar a assinatura do SDK, aplique o adaptador no frontend da aplicação nova, no mesmo workspace da API. Não altere o repositório de origem para fazê-lo funcionar. Caso contrário, preserve a interface consumida pelo frontend ou adapte somente os consumidores no escopo. Não fixe ORM nem ferramenta de migration; isso vem do projeto e da task.

Valide dados, regras e autorização no servidor. Perfil no menu não substitui autorização da API. Quando aplicável, filtre por unidade/escopo da identidade validada e confira autorização para leitura e escrita por ID; não confie na unidade enviada pelo cliente.

Use consultas parametrizadas e contratos aprovados para relações, filtros, ordenação e paginação. Não altere fórmulas de métricas ou tratamento de datas por suposição. Datas civis YYYY-MM-DD devem manter o dia do contrato em vez de ganhar deslocamento por conversão UTC. Instante UTC em Python 3.12 usa `datetime.now(UTC)`. `datetime.utcnow()` não entra no código.

Teste os caminhos alterados com fixtures conhecidas: sucesso, entrada inválida e negação de acesso quando aplicáveis. Cubra paginação, datas ou métricas somente quando afetadas. Se regras ou resultados esperados forem ambíguos, use PLAN_CLARIFICATION_REQUIRED.

Informe arquivos/artefatos e validação no contrato único. Não faça auditoria de todos os endpoints nem migração de partes fora da task.

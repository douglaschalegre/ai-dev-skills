# integrate_sso

Exija a especificação oficial referenciada na task para protocolo, endpoints, claims, mapeamento de perfil/unidade e comportamento de sessão. Sem definição necessária, devolva PLAN_CLARIFICATION_REQUIRED; não invente configuração iDigital.

Implemente o fluxo e a validação de identidade conforme o contrato: assinatura, emissor, audiência, expiração e claims exigidos quando o protocolo usar tokens. Aplique autorização na API, não somente na interface.

Use as decisões fornecidas para armazenamento, renovação, logout e erros. Se houver alternativas relevantes não escolhidas, devolva TRADEOFF_DECISION_REQUIRED com consequências e recomendação.

Use somente credenciais injetadas e sandbox autorizado. Nunca exponha tokens ou segredos ao modelo, a logs ou a artefatos. Use mocks/fixtures locais para validações locais; não apresente teste com mock como integração real. Se homologação for necessária ao aceite e estiver indisponível, devolva DIRECTION_REQUIRED.

Registre resultado e limitações pelo contrato comum. Não altere IdP ou recursos externos.

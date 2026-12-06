# Aprovar plano

Leia [AI Supported Dev](../SKILL.md) e a seção de aprovação de [workflow de orquestracao](../references/orquestracao/workflow.md).

A pessoa já revisou o plano. Grave essa decisão e pare.

Se o caminho do markdown não veio na mensagem, peça o caminho e não altere arquivos. Com o caminho, execute:

```sh
python3 <pasta-da-skill>/scripts/orquestracao/aprovar_plano.py <caminho-do-plano.md>
```

O script troca `- Revisão: pendente` por `- Revisão: aprovada` no plano e a revisão desse plano em cada task que o referencia. Não edite os YAML à mão. Não despache tasks, não implemente e não suba containers. Mostre o que o script alterou.

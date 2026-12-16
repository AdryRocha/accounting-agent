# Segurança

O AccountingAgent é um projeto educacional e experimental. Use dados fictícios ou anonimizados nas simulações. Credenciais ficam em variáveis de ambiente ou em arquivo local ignorado. O [modelo de configuração](.env.example) deixa a chave vazia. Os comandos offline do [README](README.md) dispensam acesso ao provedor.

## Relatar um problema

Use um meio privado previamente autorizado pela responsável pelo projeto. Um canal público de segurança permanece pendente de aprovação. Inclua a revisão afetada, o componente, o impacto observado e uma descrição sanitizada. Mantenha segredos, dados pessoais, documentos fiscais e saídas sensíveis fora do relato.

A triagem deve avaliar alcance, referências Git afetadas e necessidade de contenção. Se houver credencial exposta, encaminhe a revogação ou rotação à pessoa responsável. Registre as evidências com valores mascarados e obtenha autorização para qualquer alteração de histórico, referências ou visibilidade.

## Controles da versão atual

- As ações e os argumentos passam por validação de schema e regras determinísticas antes da execução.
- O registro fictício ocorre em memória. Solicitações de aprovação se vinculam à proposta pendente e têm consumo único.
- A validação integrada simula respostas por padrão e registra métricas estruturadas. O modo real exige seleção explícita e autorização.
- O caminho com orçamento projeta o consumo antes da chamada e pode interromper diante do limite ou de consumo desconhecido. Os valores projetados têm finalidade didática.

O [AGENTS.md](AGENTS.md) define permissões e aprovações. A falha de namespace do Bubblewrap no Dev Container está registrada no [G00.3](docs/gates/G00.3.md). As autorizações para execuções fora do sandbox são pontuais.

## Pendências pré-publicação

Em 16/12/2026, a responsável confirmou a titularidade do endereço identificado como E1 na auditoria local e autorizou expressamente sua divulgação no histórico público do AccountingAgent. A autorização abrange os commits e tags existentes que contêm E1. Os commits, hashes e tags são preservados, e o Git local mantém o endereço `noreply` da conta para operações futuras.

O repositório permanece privado. Estão abertas a revisão de autorização para redistribuir materiais acadêmicos e a conferência remota de branches, tags, pull requests, releases e anexos, GitHub Actions, logs, artefatos, permissões e deployments. A alteração de visibilidade depende de aprovação humana específica.

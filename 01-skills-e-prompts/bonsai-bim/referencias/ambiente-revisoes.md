# Ambiente, revisões e automação

## Instalação do Bonsai Studio

Instale uma versão compatível do Blender. Nas preferências, abra Get Extensions, habilite o acesso on-line se autorizado, procure Bonsai e instale a extensão. Confira a lista de extensões e a presença de Open IFC Project no menu File. Salve as preferências do Blender se desejar manter a configuração.

Registre as versões utilizadas. Consulte as instruções oficiais para instalação manual, versões de teste e requisitos específicos. A skill fornece orientação para agentes e não instala o Blender ou a extensão no computador.

## Revisões com Git

Salve o IFC em uma pasta exclusiva do projeto. No painel IFC Git do Bonsai, adicione o arquivo ao repositório existente ou avalie a criação de um repositório na pasta do projeto. Salve o IFC antes de registrar uma revisão.

Revise as alterações e registre um commit com escopo e revisão. Quando a função estiver disponível, use a visualização de diferenças para inspecionar objetos alterados. Confirme também os dados não geométricos relevantes. Faça cópias de segurança antes de descartar alterações.

Para colaboração, defina a estratégia de branches e o destino remoto. Verifique as regras de acesso e o conteúdo antes de enviar arquivos. Modelos binários grandes podem exigir uma estratégia própria de armazenamento. Não inclua credenciais ou dados pessoais em repositórios públicos.

## Automação com IfcOpenShell

Use uma instalação compatível do IfcOpenShell em ambiente isolado. Leia o IFC com `ifcopenshell.open` e consulte entidades com `by_type`. Utilize GlobalId para localizar elementos entre revisões quando a identidade tiver sido preservada.

Para validar o esquema, consulte a ajuda de `python -m ifcopenshell.validate -h`. A documentação descreve opções como `--rules`. Registre a versão, o comando, o arquivo de entrada e a saída. A validação formal não comprova requisitos específicos de projeto.

Em rotinas de edição, escreva em novo arquivo, reabra o resultado e compare contagens, vínculos e propriedades relevantes. Teste em um modelo de exemplo antes de aplicar ao arquivo de trabalho.

## Diagnóstico

Registre a operação, a versão, a mensagem de erro e uma reprodução mínima. Verifique unidades, esquema, caminhos, permissões e dependências. Ao compartilhar um relato público, remova dados sensíveis do modelo e dos registros.

## Fontes

- [Instalação no Bonsai](https://docs.bonsaibim.org/studio/quickstart/installation.html)
- [Revisões com Git](https://docs.bonsaibim.org/studio/guides/authoring/git_support.html)
- [Solução de problemas](https://docs.bonsaibim.org/studio/guides/troubleshooting.html)
- [Python no IfcOpenShell](https://docs.ifcopenshell.org/ifcopenshell-python/hello_world.html)
- [Validação no IfcOpenShell](https://docs.ifcopenshell.org/autoapi/ifcopenshell/validate/index.html)

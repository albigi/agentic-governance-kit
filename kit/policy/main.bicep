// One-click deployment of the kit's BSI Grundschutz++ baseline: the custom initiative and one
// assignment for one archetype, at the management group you deploy to. Report-only by default.
// azuredeploy.json is this file compiled for the Deploy to Azure button; after any change run
// `az bicep build --file kit/policy/main.bicep --outfile kit/policy/azuredeploy.json`.
targetScope = 'managementGroup'

@description('Landing-zone archetype whose baseline to assign. It sets the effect of every policy in the initiative.')
@allowed(['public', 'corp', 'online', 'confidential-corp', 'confidential-online'])
param archetype string = 'corp'

@description('DoNotEnforce reports every result, Deny included, and blocks nothing. Default enforces the Deny effects (corp and confidential-corp: storage public network access).')
@allowed(['DoNotEnforce', 'Default'])
param enforcementMode string = 'DoNotEnforce'

var baseline = loadJsonContent('bsi-assignments.json', '$.assignments')[archetype]

module initiative 'bsi-initiative.bicep' = {
  name: 'ack-bsi-initiative'
}

module assignment 'policy-assignment.bicep' = {
  name: 'ack-${baseline.name}'
  params: {
    name: baseline.name
    displayName: 'BSI Grundschutz++ baseline: ${archetype}'
    assignmentDescription: baseline.description
    policyDefinitionId: initiative.outputs.id
    parameters: baseline.parameters
    nonComplianceMessage: 'Violates the BSI Grundschutz++ baseline of the ${archetype} archetype. Request an exception through your exception process (BSI UMS.5.1, UMS.5.2).'
    enforcementMode: enforcementMode
    metadata: { source: 'kit/controls/profiles/${baseline.profile}.profile.json' }
  }
}

output initiativeId string = initiative.outputs.id
output assignmentId string = assignment.outputs.id

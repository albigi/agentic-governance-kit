// Custom initiative "BSI Grundschutz++ (AGK-Auszug)". The definition is generated from the OSCAL
// mapping: edit kit/controls, then run `uv run ack-kit-content generate`. Never edit the JSON.
targetScope = 'managementGroup'

var initiative = loadJsonContent('bsi-initiative.json')

resource definition 'Microsoft.Authorization/policySetDefinitions@2025-01-01' = {
  name: initiative.name
  properties: initiative.properties
}

@description('Resource ID of the initiative, for assignments at this management group or below.')
output id string = definition.id

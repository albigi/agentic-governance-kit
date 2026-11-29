// One Azure Policy assignment at management-group scope. It has no managed identity, so it suits
// only definitions without deployIfNotExists or modify effects (true for the kit's BSI initiative).
targetScope = 'managementGroup'

@description('Assignment name; at most 24 characters at management-group scope.')
@maxLength(24)
param name string

param displayName string

param assignmentDescription string = ''

@description('Policy or initiative definition ID.')
param policyDefinitionId string

@description('Version pattern for a built-in definition, e.g. 1.*.*; empty for the latest version.')
param definitionVersion string = ''

@description('Assignment parameters as { name: { value: ... } }.')
param parameters object = {}

@description('Effect overrides, e.g. to audit selected policies of an initiative.')
param overrides array = []

param nonComplianceMessage string = ''

@description('DoNotEnforce reports instead of denying.')
@allowed(['Default', 'DoNotEnforce'])
param enforcementMode string = 'Default'

param metadata object = {}

resource assignment 'Microsoft.Authorization/policyAssignments@2025-01-01' = {
  name: name
  properties: {
    displayName: displayName
    description: assignmentDescription
    policyDefinitionId: policyDefinitionId
    definitionVersion: empty(definitionVersion) ? null : definitionVersion
    parameters: parameters
    overrides: empty(overrides) ? null : overrides
    nonComplianceMessages: empty(nonComplianceMessage) ? [] : [{ message: nonComplianceMessage }]
    enforcementMode: enforcementMode
    metadata: metadata
  }
}

output id string = assignment.id

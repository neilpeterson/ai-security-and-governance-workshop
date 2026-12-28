// Host B: a Foundry resource whose hosted agents run inside our network. The network can only be set
// when the resource is created, so this one is separate from the resource that holds the models. It follows
// the same rules: Entra sign-in only, restricted outbound access, a default-deny firewall and audit logs.

param name string
param registryName string
@description('The resource group that holds the network.')
param estateGroup string
@description('Log Analytics workspace for the audit logs.')
param logsId string
@description('The one public IPv4 address allowed to deploy and call the agent.')
param clientIp string
@description('Object ID of the person who deploys and calls the agent.')
param adminObjectId string
param location string = resourceGroup().location

resource registry 'Microsoft.ContainerRegistry/registries@2023-07-01' existing = { name: registryName }
resource subnet 'Microsoft.Network/virtualNetworks/subnets@2024-05-01' existing = {
  name: 'vnet-agent/foundry'
  scope: resourceGroup(estateGroup)
}

resource foundry 'Microsoft.CognitiveServices/accounts@2025-06-01' = {
  name: name
  location: location
  kind: 'AIServices'
  sku: { name: 'S0' }
  identity: { type: 'SystemAssigned' }
  properties: {
    allowProjectManagement: true
    customSubDomainName: name
    disableLocalAuth: true
    restrictOutboundNetworkAccess: true
    allowedFqdnList: []
    publicNetworkAccess: 'Enabled' // You call the agent from your Mac, signed in with Entra.
    networkAcls: { defaultAction: 'Deny', bypass: 'None', ipRules: [{ value: clientIp }], virtualNetworkRules: [] }
    networkInjections: [{ scenario: 'agent', subnetArmId: subnet.id, useMicrosoftManagedNetwork: false }]
  }

  resource project 'projects' = {
    name: 'agent-host'
    location: location
    identity: { type: 'SystemAssigned' }
    properties: {}
  }
}

resource audit 'Microsoft.Insights/diagnosticSettings@2021-05-01-preview' = {
  scope: foundry
  name: 'logs-ai-services'
  properties: {
    workspaceId: logsId
    logs: [{ enabled: true, categoryGroup: 'AllLogs' }, { enabled: true, categoryGroup: 'Audit' }]
    metrics: [{ enabled: true, category: 'AllMetrics' }]
  }
}

resource pull 'Microsoft.Authorization/roleAssignments@2022-04-01' = {
  scope: registry
  name: guid(registry.id, foundry::project.id, 'pull')
  properties: {
    principalId: foundry::project.identity.principalId
    principalType: 'ServicePrincipal'
    roleDefinitionId: subscriptionResourceId(
      'Microsoft.Authorization/roleDefinitions',
      '7f951dda-4ed3-4680-a7ca-43fe172d538d' // AcrPull
    )
  }
}

resource deployer 'Microsoft.Authorization/roleAssignments@2022-04-01' = {
  scope: foundry
  name: guid(foundry.id, adminObjectId, 'foundry-user')
  properties: {
    principalId: adminObjectId
    principalType: 'User'
    roleDefinitionId: subscriptionResourceId(
      'Microsoft.Authorization/roleDefinitions',
      '53ca6127-db72-4b80-b1b0-d745d6d5456d' // Foundry User
    )
  }
}

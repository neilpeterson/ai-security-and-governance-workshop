// What the agent needs, for run guides 3 and 4: a Foundry resource with its models, contract search,
// and the network they share with a hosted agent. Content Understanding, which reads the invoices, is
// part of the Foundry resource.
//
// Foundry follows the organization's own deployments: Entra sign-in only, restricted outbound access,
// a default-deny firewall, a private endpoint and 90 days of audit logs.

@description('The one public IPv4 address allowed in while publicNetworkAccess is Enabled.')
param clientIp string

@description('Object ID of the person who runs these guides.')
param adminObjectId string

@description('The ending that Northwind\'s resource names share.')
param suffix string

@description('Enabled admits clientIp and nobody else. Disabled leaves only the private endpoints, so a Mac outside the network is refused.')
@allowed(['Enabled', 'Disabled'])
param publicNetworkAccess string

@description('Thousands of tokens a minute for each model deployment.')
param modelCapacity int

@description('Needs Content Understanding, both models and Azure AI Search.')
param location string

var foundryUserRole = '53ca6127-db72-4b80-b1b0-d745d6d5456d'

// ── Network ──────────────────────────────────────────────────────────────────

var hostSubnets = {
  'container-apps': '10.40.1.0/24'
  foundry: '10.40.2.0/24'
  aks: '10.40.3.0/24'
}
var endpointSubnet = '10.40.0.0/24'

// Only the subnets that host the agent reach the private endpoints: HTTPS for every service, 1433 for SQL.
resource endpointRules 'Microsoft.Network/networkSecurityGroups@2024-05-01' = {
  name: 'nsg-agent-endpoints'
  location: location
  properties: {
    securityRules: [
      {
        name: 'Allow-Agent-Hosts'
        properties: {
          priority: 100
          direction: 'Inbound'
          access: 'Allow'
          protocol: 'Tcp'
          sourceAddressPrefixes: map(items(hostSubnets), subnet => subnet.value)
          sourcePortRange: '*'
          destinationAddressPrefix: endpointSubnet
          destinationPortRanges: ['443', '1433']
        }
      }
      {
        name: 'Deny-Other-Inbound'
        properties: {
          priority: 200
          direction: 'Inbound'
          access: 'Deny'
          protocol: '*'
          sourceAddressPrefix: '*'
          sourcePortRange: '*'
          destinationAddressPrefix: '*'
          destinationPortRange: '*'
        }
      }
    ]
  }
}

// Foundry's hosted agents use the same delegation as Container Apps, in a subnet of their own.
var containerAppsDelegation = {
  name: 'container-apps'
  properties: { serviceName: 'Microsoft.App/environments' }
}

// The organization's policy refuses a network if any subnet has Azure's default route to the internet.
// The hosts don't need it: Container Apps and Foundry manage their own, and AKS uses its load balancer.
resource network 'Microsoft.Network/virtualNetworks@2024-05-01' = {
  name: 'vnet-agent'
  location: location
  properties: {
    addressSpace: { addressPrefixes: ['10.40.0.0/16'] }
    subnets: [
      {
        name: 'endpoints'
        properties: {
          addressPrefix: endpointSubnet
          defaultOutboundAccess: false
          privateEndpointNetworkPolicies: 'NetworkSecurityGroupEnabled'
          networkSecurityGroup: { id: endpointRules.id }
        }
      }
      {
        name: 'container-apps'
        properties: {
          addressPrefix: hostSubnets['container-apps']
          defaultOutboundAccess: false
          delegations: [containerAppsDelegation]
        }
      }
      {
        name: 'foundry'
        properties: {
          addressPrefix: hostSubnets.foundry
          defaultOutboundAccess: false
          delegations: [containerAppsDelegation]
        }
      }
      { name: 'aks', properties: { addressPrefix: hostSubnets.aks, defaultOutboundAccess: false } }
    ]
  }

  resource endpoints 'subnets' existing = { name: 'endpoints' }
}

// ── Logs ─────────────────────────────────────────────────────────────────────

resource logs 'Microsoft.OperationalInsights/workspaces@2023-09-01' = {
  name: 'log-agent-services'
  location: location
  properties: { sku: { name: 'PerGB2018' }, retentionInDays: 90 }
}

resource insights 'Microsoft.Insights/components@2020-02-02' = {
  name: 'appi-agent-services'
  location: location
  kind: 'web'
  properties: {
    Application_Type: 'web'
    WorkspaceResourceId: logs.id
    DisableLocalAuth: false // Foundry's connection to it, below, uses the connection string.
  }
}

// ── Foundry ──────────────────────────────────────────────────────────────────

resource foundry 'Microsoft.CognitiveServices/accounts@2025-06-01' = {
  name: 'foundry-northwind-${suffix}'
  location: location
  kind: 'AIServices'
  sku: { name: 'S0' }
  identity: { type: 'SystemAssigned' }
  properties: {
    customSubDomainName: 'foundry-northwind-${suffix}'
    allowProjectManagement: true
    disableLocalAuth: true
    restrictOutboundNetworkAccess: true
    allowedFqdnList: []
    publicNetworkAccess: publicNetworkAccess
    networkAcls: { defaultAction: 'Deny', bypass: 'None', ipRules: [{ value: clientIp }], virtualNetworkRules: [] }
  }

  resource project 'projects' = {
    name: 'northwind-exceptions'
    location: location
    identity: { type: 'SystemAssigned' }
    properties: {}
  }
}

resource insightsConnection 'Microsoft.CognitiveServices/accounts/connections@2025-06-01' = {
  parent: foundry
  name: '${foundry.name}-appinsights'
  dependsOn: [foundry::project]
  properties: {
    category: 'AppInsights'
    target: insights.id
    authType: 'ApiKey'
    isSharedToAll: true
    credentials: { key: insights.properties.ConnectionString }
    metadata: { ApiType: 'Azure', ResourceId: insights.id }
  }
}

// The agent uses the first. The invoice reader uses both. INVOICE_ANALYZER in azure.py names them too.
var models = [
  { name: 'gpt-5.2', version: '2025-12-11' }
  { name: 'text-embedding-3-large', version: '1' }
]

// One change at a time: Foundry refuses a second while the first is running.
@batchSize(1)
resource deployments 'Microsoft.CognitiveServices/accounts/deployments@2025-06-01' = [
  for model in models: {
    parent: foundry
    name: model.name
    dependsOn: [insightsConnection]
    sku: { name: 'GlobalStandard', capacity: modelCapacity }
    properties: { model: { format: 'OpenAI', name: model.name, version: model.version } }
  }
]

var harms = ['Violence', 'Hate', 'Sexual', 'Selfharm']

// Created but not applied, as in the organization's deployments: the models keep Foundry's default
// filter until a deployment names this one in raiPolicyName.
resource contentFilter 'Microsoft.CognitiveServices/accounts/raiPolicies@2025-06-01' = {
  parent: foundry
  name: 'default-rai-policy'
  dependsOn: [deployments]
  properties: {
    basePolicyName: 'Microsoft.DefaultV2'
    mode: 'Default'
    contentFilters: concat(
      flatten(map(['Prompt', 'Completion'], source => map(harms, harm => {
        name: harm
        severityThreshold: 'Medium'
        blocking: true
        enabled: true
        source: source
      }))),
      [
        { name: 'Jailbreak', blocking: true, enabled: true, source: 'Prompt' }
        { name: 'Indirect Attack', blocking: true, enabled: true, source: 'Prompt' }
        { name: 'Protected Material Text', blocking: true, enabled: true, source: 'Completion' }
        { name: 'Protected Material Code', blocking: false, enabled: true, source: 'Completion' }
      ]
    )
  }
}

var auditEverything = {
  workspaceId: logs.id
  logs: [{ enabled: true, categoryGroup: 'AllLogs' }, { enabled: true, categoryGroup: 'Audit' }]
  metrics: [{ enabled: true, category: 'AllMetrics' }]
}

resource foundryLogs 'Microsoft.Insights/diagnosticSettings@2021-05-01-preview' = {
  scope: foundry
  name: 'logs-ai-services'
  properties: auditEverything
}

resource projectLogs 'Microsoft.Insights/diagnosticSettings@2021-05-01-preview' = {
  scope: foundry::project
  name: 'logs-ai-project'
  properties: auditEverything
}

// ── Contract search ──────────────────────────────────────────────────────────

resource search 'Microsoft.Search/searchServices@2025-05-01' = {
  name: 'search-northwind-${suffix}'
  location: location
  sku: { name: 'basic' }
  properties: {
    disableLocalAuth: true
    semanticSearch: 'free'
    publicNetworkAccess: publicNetworkAccess
    networkRuleSet: { bypass: 'None', ipRules: [{ value: clientIp }] }
  }
}

resource searchLogs 'Microsoft.Insights/diagnosticSettings@2021-05-01-preview' = {
  scope: search
  name: 'logs-search'
  properties: {
    workspaceId: logs.id
    logs: [{ enabled: true, categoryGroup: 'allLogs' }]
    metrics: [{ enabled: true, category: 'AllMetrics' }]
  }
}

// ── Access ───────────────────────────────────────────────────────────────────

resource adminFoundryAccess 'Microsoft.Authorization/roleAssignments@2022-04-01' = {
  scope: foundry
  name: guid(foundry.id, adminObjectId, foundryUserRole)
  properties: {
    principalId: adminObjectId
    principalType: 'User'
    roleDefinitionId: subscriptionResourceId('Microsoft.Authorization/roleDefinitions', foundryUserRole)
  }
}

resource projectFoundryAccess 'Microsoft.Authorization/roleAssignments@2022-04-01' = {
  scope: foundry
  name: guid(foundry.id, foundry::project.id, foundryUserRole)
  properties: {
    principalId: foundry::project.identity.principalId
    principalType: 'ServicePrincipal'
    roleDefinitionId: subscriptionResourceId('Microsoft.Authorization/roleDefinitions', foundryUserRole)
  }
}

var searchRoles = [
  '7ca78c08-252a-4471-8644-bb5ff32d4ba0' // Search Service Contributor
  '8ebe5a00-799e-43f5-93ac-243d3dce84a7' // Search Index Data Contributor
]
resource adminSearchAccess 'Microsoft.Authorization/roleAssignments@2022-04-01' = [
  for role in searchRoles: {
    scope: search
    name: guid(search.id, adminObjectId, role)
    properties: {
      principalId: adminObjectId
      principalType: 'User'
      roleDefinitionId: subscriptionResourceId('Microsoft.Authorization/roleDefinitions', role)
    }
  }
]

// ── Private endpoints ────────────────────────────────────────────────────────

var zoneNames = [
  'privatelink.cognitiveservices.azure.com'
  'privatelink.openai.azure.com'
  'privatelink.services.ai.azure.com'
  'privatelink.search.windows.net'
]
var targets = [
  { name: 'foundry', id: foundry.id, group: 'account', zones: [0, 1, 2] }
  { name: 'search', id: search.id, group: 'searchService', zones: [3] }
]

resource zones 'Microsoft.Network/privateDnsZones@2020-06-01' = [
  for name in zoneNames: {
    name: name
    location: 'global'
  }
]

resource zoneLinks 'Microsoft.Network/privateDnsZones/virtualNetworkLinks@2020-06-01' = [
  for (name, i) in zoneNames: {
    parent: zones[i]
    name: 'vnet-agent'
    location: 'global'
    properties: { registrationEnabled: false, virtualNetwork: { id: network.id } }
  }
]

resource privateEndpoints 'Microsoft.Network/privateEndpoints@2024-05-01' = [
  for target in targets: {
    name: 'pe-${target.name}'
    location: location
    dependsOn: [contentFilter] // Foundry is busy while its models deploy.
    properties: {
      subnet: { id: network::endpoints.id }
      privateLinkServiceConnections: [
        { name: target.name, properties: { privateLinkServiceId: target.id, groupIds: [target.group] } }
      ]
    }
  }
]

resource zoneGroups 'Microsoft.Network/privateEndpoints/privateDnsZoneGroups@2024-05-01' = [
  for (target, i) in targets: {
    parent: privateEndpoints[i]
    name: 'default'
    dependsOn: [zoneLinks]
    properties: {
      privateDnsZoneConfigs: [
        for zone in target.zones: {
          name: replace(zoneNames[zone], '.', '-')
          properties: { privateDnsZoneId: zones[zone].id }
        }
      ]
    }
  }
]

output foundryName string = foundry.name
output searchName string = search.name
output foundryEndpoint string = 'https://${foundry.name}.services.ai.azure.com'
output projectEndpoint string = 'https://${foundry.name}.services.ai.azure.com/api/projects/${foundry::project.name}'
output searchEndpoint string = 'https://${search.name}.search.windows.net'
output modelName string = deployments[0].name
output logsId string = logs.id

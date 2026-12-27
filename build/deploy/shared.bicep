// What every way of hosting the agent needs: a network that reaches Northwind's systems privately,
// a registry for the image, and a place to keep drafts until a person approves them.

@description('The public IPv4 address that approvals come from.')
param clientIp string
@description('Object ID of the person who runs these guides. They approve drafts, so they can read and write them.')
param adminObjectId string
param estateGroup string
param sqlServerName string
param estateStorageName string
param ticketApiName string
@description('The ending that Northwind\'s resource names share.')
param suffix string
param location string = resourceGroup().location

resource sql 'Microsoft.Sql/servers@2023-08-01' existing = {
  name: sqlServerName
  scope: resourceGroup(estateGroup)
}
resource files 'Microsoft.Storage/storageAccounts@2023-05-01' existing = {
  name: estateStorageName
  scope: resourceGroup(estateGroup)
}
resource ticketApi 'Microsoft.Web/sites@2024-04-01' existing = {
  name: ticketApiName
  scope: resourceGroup(estateGroup)
}

resource network 'Microsoft.Network/virtualNetworks@2024-05-01' = {
  name: 'vnet-agent'
  location: location
  properties: {
    addressSpace: { addressPrefixes: ['10.40.0.0/16'] }
    subnets: [
      { name: 'endpoints', properties: { addressPrefix: '10.40.0.0/24' } }
      { name: 'container-apps', properties: { addressPrefix: '10.40.1.0/24', delegations: [containerAppsDelegation] } }
      { name: 'foundry', properties: { addressPrefix: '10.40.2.0/24', delegations: [containerAppsDelegation] } }
      { name: 'aks', properties: { addressPrefix: '10.40.3.0/24' } }
    ]
  }

  resource endpoints 'subnets' existing = { name: 'endpoints' }
}
// Foundry's hosted agents use the same delegation as Container Apps, in a subnet of their own.
var containerAppsDelegation = {
  name: 'container-apps'
  properties: { serviceName: 'Microsoft.App/environments' }
}

resource state 'Microsoft.Storage/storageAccounts@2023-05-01' = {
  name: 'stagent${suffix}'
  location: location
  kind: 'StorageV2'
  sku: { name: 'Standard_LRS' }
  properties: {
    publicNetworkAccess: 'Enabled'
    networkAcls: { defaultAction: 'Deny', bypass: 'None', ipRules: [{ value: clientIp, action: 'Allow' }] }
    allowBlobPublicAccess: false
    allowSharedKeyAccess: false
    minimumTlsVersion: 'TLS1_2'
  }

  resource blobs 'blobServices' = {
    name: 'default'
    resource drafts 'containers' = { name: 'agent-state' }
  }
}

resource approverAccess 'Microsoft.Authorization/roleAssignments@2022-04-01' = {
  scope: state
  name: guid(state.id, adminObjectId, 'blob-contributor')
  properties: {
    principalId: adminObjectId
    principalType: 'User'
    roleDefinitionId: subscriptionResourceId(
      'Microsoft.Authorization/roleDefinitions',
      'ba92f5b4-2d11-453d-a403-e96b0029c9fe' // Storage Blob Data Contributor
    )
  }
}

resource registry 'Microsoft.ContainerRegistry/registries@2023-07-01' = {
  name: 'acragent${suffix}'
  location: location
  sku: { name: 'Basic' }
  properties: { adminUserEnabled: false }
}

// Private endpoints, because Northwind's firewalls admit addresses and a hosted agent has no fixed one.
var targets = [
  { name: 'sql', id: sql.id, group: 'sqlServer', zone: 'privatelink${environment().suffixes.sqlServerHostname}' }
  { name: 'files', id: files.id, group: 'file', zone: 'privatelink.file.${environment().suffixes.storage}' }
  { name: 'ticket-api', id: ticketApi.id, group: 'sites', zone: 'privatelink.azurewebsites.net' }
  { name: 'state', id: state.id, group: 'blob', zone: 'privatelink.blob.${environment().suffixes.storage}' }
]

resource zones 'Microsoft.Network/privateDnsZones@2020-06-01' = [
  for target in targets: {
    name: target.zone
    location: 'global'
  }
]

resource zoneLinks 'Microsoft.Network/privateDnsZones/virtualNetworkLinks@2020-06-01' = [
  for (target, i) in targets: {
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
    properties: { privateDnsZoneConfigs: [{ name: target.name, properties: { privateDnsZoneId: zones[i].id } }] }
  }
]

output registryName string = registry.name
output stateUrl string = '${state.properties.primaryEndpoints.blob}agent-state'

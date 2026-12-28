// Northwind's mock estate (module 2.1): Azure SQL, a storage account and the ticket API. Also the services
// the agent needs, in agent-services.bicep, unless deployAi is false.
// Every service has a public endpoint that admits only clientIp. SQL also admits the API.

@description('The one public IPv4 address allowed in. deploy.sh passes it, so it is never stored in the repo.')
param clientIp string

@description('Object ID and name of the Entra user who administers SQL and loads the data.')
param adminObjectId string
param adminName string

// Regions differ by subscription: East US 2 refused new SQL servers, and Central US had no App Service quota.
param location string = resourceGroup().location

@description('App Service plan size. Some subscriptions have no quota for B1.')
param appServiceSku string = 'B1'

@description('Optional suffix for names that would collide with an existing deployment in another region.')
param regionalNameSuffix string = ''

@description('Also deploy Foundry, its models and contract search. Stages 1 and 2 do not need them.')
param deployAi bool = true

@description('Region for the agent\'s services. It can differ from location, because fewer regions offer them all.')
param aiLocation string = 'swedencentral'

@description('Enabled admits only clientIp to Foundry and search. Disabled leaves only their private endpoints.')
@allowed(['Enabled', 'Disabled'])
param aiPublicNetworkAccess string = 'Enabled'

@description('Thousands of tokens a minute for each model deployment.')
param modelCapacity int = 50

var suffix = take(uniqueString(resourceGroup().id, location), 8)

resource apiIdentity 'Microsoft.ManagedIdentity/userAssignedIdentities@2023-01-31' = {
  name: 'id-ticket-api${regionalNameSuffix}'
  location: location
}

resource sql 'Microsoft.Sql/servers@2023-08-01' = {
  name: 'sql-northwind-${suffix}'
  location: location
  properties: {
    minimalTlsVersion: '1.2'
    publicNetworkAccess: 'Enabled'
    administrators: {
      administratorType: 'ActiveDirectory'
      principalType: 'User'
      login: adminName
      sid: adminObjectId
      tenantId: tenant().tenantId
      azureADOnlyAuthentication: true // No SQL logins or passwords.
    }
  }

  resource database 'databases' = {
    name: 'northwind'
    location: location
    sku: { name: 'Basic', tier: 'Basic' }
    properties: { requestedBackupStorageRedundancy: 'Local' }
  }
}

resource storage 'Microsoft.Storage/storageAccounts@2023-05-01' = {
  name: 'stnw${suffix}'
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

  resource files 'fileServices' = {
    name: 'default'
    resource share 'shares' = { name: 'ap-share', properties: { shareQuota: 5 } }
    resource confidential 'shares' = { name: 'ap-confidential', properties: { shareQuota: 5 } }
  }

  resource blobs 'blobServices' = {
    name: 'default'
    resource contracts 'containers' = { name: 'contracts' }
  }
}

// Account keys are off, so the admin needs data roles to load the shares and browse the blobs.
var adminRoles = [
  '69566ab7-960f-475b-8e7c-b3118f30c6bd' // Storage File Data Privileged Contributor
  '2a2b9908-6ea1-4ae2-8e65-a410df84e7d1' // Storage Blob Data Reader
]
resource adminAccess 'Microsoft.Authorization/roleAssignments@2022-04-01' = [
  for role in adminRoles: {
    scope: storage
    name: guid(storage.id, adminObjectId, role)
    properties: {
      principalId: adminObjectId
      principalType: 'User'
      roleDefinitionId: subscriptionResourceId('Microsoft.Authorization/roleDefinitions', role)
    }
  }
]

resource plan 'Microsoft.Web/serverfarms@2024-04-01' = {
  name: 'asp-northwind${regionalNameSuffix}'
  location: location
  kind: 'linux'
  sku: { name: appServiceSku }
  properties: { reserved: true }
}

resource api 'Microsoft.Web/sites@2024-04-01' = {
  name: 'app-ticket-api-${suffix}'
  location: location
  kind: 'app,linux'
  identity: { type: 'UserAssigned', userAssignedIdentities: { '${apiIdentity.id}': {} } }
  properties: {
    serverFarmId: plan.id
    httpsOnly: true
    // Said outright, because a private endpoint (run guide 4) would otherwise close the public address.
    publicNetworkAccess: 'Enabled'
    siteConfig: {
      linuxFxVersion: 'PYTHON|3.12'
      appCommandLine: 'uvicorn app.main:app --host 0.0.0.0 --port 8000'
      ftpsState: 'Disabled'
      minTlsVersion: '1.2'
      ipSecurityRestrictions: [{ name: 'client', action: 'Allow', priority: 100, ipAddress: '${clientIp}/32' }]
      ipSecurityRestrictionsDefaultAction: 'Deny'
      scmIpSecurityRestrictionsUseMain: true // The deployment endpoint follows the same rule.
      appSettings: [
        { name: 'SQL_SERVER', value: sql.properties.fullyQualifiedDomainName }
        { name: 'SQL_DATABASE', value: sql::database.name }
        { name: 'AZURE_CLIENT_ID', value: apiIdentity.properties.clientId }
        { name: 'SCM_DO_BUILD_DURING_DEPLOYMENT', value: 'true' }
      ]
    }
  }

  // Entra sign-in only for deployments; no publishing passwords.
  resource scmPasswords 'basicPublishingCredentialsPolicies' = { name: 'scm', properties: { allow: false } }
  resource ftpPasswords 'basicPublishingCredentialsPolicies' = { name: 'ftp', properties: { allow: false } }
}

// A module, because Bicep cannot loop over addresses that are only known once the app exists.
module firewall 'sql-firewall.bicep' = {
  name: 'sql-firewall'
  params: {
    serverName: sql.name
    addresses: concat([clientIp], split(api.properties.possibleOutboundIpAddresses, ','))
  }
}

module agentServices 'agent-services.bicep' = if (deployAi) {
  name: 'agent-services'
  params: {
    clientIp: clientIp
    adminObjectId: adminObjectId
    suffix: suffix
    publicNetworkAccess: aiPublicNetworkAccess
    modelCapacity: modelCapacity
    location: aiLocation
  }
}

output sqlServer string = sql.properties.fullyQualifiedDomainName
output sqlDatabase string = sql::database.name
output filesEndpoint string = storage.properties.primaryEndpoints.file
output apiName string = api.name
output apiUrl string = 'https://${api.properties.defaultHostName}'
output apiIdentityName string = apiIdentity.name
output apiIdentityClientId string = apiIdentity.properties.clientId

// Empty when deployAi is false.
output aiLocation string = deployAi ? aiLocation : ''
output foundryName string = deployAi ? agentServices!.outputs.foundryName : ''
output searchName string = deployAi ? agentServices!.outputs.searchName : ''
output foundryEndpoint string = deployAi ? agentServices!.outputs.foundryEndpoint : ''
output projectEndpoint string = deployAi ? agentServices!.outputs.projectEndpoint : ''
output searchEndpoint string = deployAi ? agentServices!.outputs.searchEndpoint : ''
output modelName string = deployAi ? agentServices!.outputs.modelName : ''
output logsId string = deployAi ? agentServices!.outputs.logsId : ''

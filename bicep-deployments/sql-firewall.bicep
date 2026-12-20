param serverName string
param addresses string[]

resource server 'Microsoft.Sql/servers@2023-08-01' existing = {
  name: serverName
}

@batchSize(5)
resource rules 'Microsoft.Sql/servers/firewallRules@2023-08-01' = [
  for address in addresses: {
    parent: server
    name: 'allow-${address}'
    properties: { startIpAddress: address, endIpAddress: address }
  }
]

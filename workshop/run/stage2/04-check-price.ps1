$rate = Erp "SELECT item_code, contract_price, price_tolerance_pct FROM agent.rate_card WHERE vendor_id = 'V-003' AND item_code = '4421'"
$rate | Format-Table
if (@($rate).Count -ne 1) { throw 'Expected one rate for item 4421.' }
$contract = [decimal]::Parse($rate.contract_price, [cultureinfo]::InvariantCulture)
$billed = 20895d / 100
$variance = [decimal]::Round(($billed - $contract) * 55, 2)
$pay = 4116734d / 100 - $variance
'Over contract: {0:P1}; variance: USD {1:N2}; amount to pay: USD {2:N2}' -f ($billed / $contract - 1), $variance, $pay

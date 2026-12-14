const modules = [
['Trip Management','Complete dispatch workflow covering vehicle indenting, vendor bidding, driver advances, loading slips and Hire Challan generation.','⌁'],
['Fleet Management','Vehicle document dashboard, service schedulers and expiry alerts for RC, permits, fitness and insurance.','▣'],
['Vehicle Tracking','Live visibility combining physical GPS hardware telemetry with Fastag toll gate signals.','◎'],
['GPS Monitoring','Sensor feeds for speeds, geofence breaches, route deviations and supported immobilizer controls.','⌖'],
['Fastag Integration','Toll transaction logs, automatic reconciliation and cash-flow balance alerts per tag.','₹'],
['POD Management','Mobile digital Proof of Delivery scanning, approval checks and billing workflow activation.','✓'],
['LR / Bilty Generation','Generate GST-aware digital Lorry Receipts with custom terms and weight-rate calculations.','▤'],
['Freight Billing','Customer billing cycles, detention and demurrage triggers, and revenue tracking.','▧'],
['Ledger Management','Transporter ledgers, driver advances, vendor payouts and balance confirmations.','≡'],
['GST Reporting','Tax compliance workflows, Reverse Charge Mechanism reports, input tax credits and reconciliation.','％'],
['E-Invoicing','NIC portal integration for e-invoice generation and IRN registration workflows.','▦'],
['Profit & Loss','Trip-level profit calculations factoring fuel, tolls, advances, driver wages and freight rates.','↗'],
['Driver Management','Driver profiles, DL verification workflows, trip history and settlement ledgers.','♙'],
['Fuel Monitoring','Diesel card tracking, mileage analytics, fuel sensor integrations and anomaly alerts.','⛽'],
['Route Optimization','Route selection to help optimize toll expenses, distance travelled and delivery time.','⇢'],
['Alerts & Notifications','SMS, email and WhatsApp updates for dispatch, delays, document expiry and POD receipts.','♢'],
['Bank Reconciliation','Payment reconciliation workflows with bank statements and payment gateway status syncing.','⌑'],
['Mobile App Access','Driver and client app access for updates, document uploads and tracking.','▯'],
['Analytics Dashboard','Business intelligence for revenue trends, fleet utilization and cost breakdowns.','◫'],
['Multi-User Access','Role-based permissions for branch managers, dispatchers, accountants and external clients.','♧']
];
const grid=document.getElementById('moduleGrid');
if(grid) grid.innerHTML=modules.map((m,i)=>`<article class="module-full reveal"><span>${String(i+1).padStart(2,'0')} / MODULE</span><div class="module-symbol">${m[2]}</div><h3>${m[0]}</h3><p>${m[1]}</p></article>`).join('');

# Odoo 19 — MCP Server Integration

Exposes Odoo 19 models to AI agents via REST and XML-RPC using the
[`mcp_server`](https://apps.odoo.com/apps/modules/17.0/mcp_server/) module
by much. GmbH.

---

## Prerequisites

- Odoo 19 running (Docker or bare metal)
- Admin access to Odoo
- PostgreSQL access for direct DB operations (optional, used in some steps)

---

## 1. Install the `mcp_server` Module

### Via Odoo Apps UI

1. Log in as admin → **Apps** → search `mcp_server`
2. Install the module
3. Upgrade all installed modules if prompted

### Via Odoo Shell (headless)

```bash
# Inside the Odoo container
python /opt/odoo/odoo-bin shell -d odoo --no-http << 'EOF'
env['ir.module.module'].search([('name','=','mcp_server')]).button_immediate_install()
EOF
```

---

## 2. Install Business Modules

Install the full business stack before exposing models, otherwise many models
won't be available. The following command installs 179 modules covering
accounting, sales, purchase, inventory, CRM, HR, project, marketing,
website, fleet, events, and e-learning:

```bash
python /opt/odoo/odoo-bin shell -d odoo --no-http << 'EOF'
to_install = [
    # Accounting & Finance
    'account', 'account_accountant', 'account_asset', 'account_budget',
    'account_payment', 'account_reports', 'account_tax_python',
    'analytic', 'payment', 'payment_stripe', 'payment_paypal',
    # Sales & CRM
    'sale_management', 'crm',
    # Purchase
    'purchase', 'purchase_requisition',
    # Inventory
    'stock', 'stock_account', 'stock_landed_costs',
    # Manufacturing
    'mrp', 'mrp_account',
    # HR & Payroll
    'hr', 'hr_contract', 'hr_expense', 'hr_holidays',
    'hr_attendance', 'hr_recruitment',
    # Project & Timesheets
    'project', 'timesheet_grid',
    # Marketing & Email
    'mass_mailing', 'marketing_automation',
    # Website & eCommerce
    'website', 'website_sale', 'website_blog', 'website_event',
    # Events & eLearning
    'event', 'slide',
    # Fleet & Maintenance
    'fleet', 'maintenance',
    # Survey
    'survey',
]
available = set(
    env['ir.module.module'].search([
        ('name', 'in', to_install),
        ('state', '!=', 'installed')
    ]).mapped('name')
)
env['ir.module.module'].search([('name','in',list(available))]).button_immediate_install()
env.cr.commit()
print(f"Installed: {len(available)} modules")
EOF
```

---

## 3. Configure MCP Model Access

After installing `mcp_server`, go to **Settings → MCP Server → Models** to
enable the models you want to expose. Alternatively configure via shell:

```bash
python /opt/odoo/odoo-bin shell -d odoo --no-http << 'EOF'
# Enable all available models for MCP access
all_models = env['ir.model'].search([])
for model in all_models:
    try:
        env['mcp.model.access'].create({
            'model_id': model.id,
            'allow_read': True,
            'allow_write': True,
            'allow_create': True,
            'allow_unlink': False,  # keep delete restricted
        })
    except Exception:
        pass
env.cr.commit()
print("MCP model access configured")
EOF
```

This approach exposed ~190 models in our setup. Adjust `allow_*` flags per
your security requirements.

---

## 4. Generate an API Key

1. **Odoo UI**: Settings → Technical → API Keys → **New**
2. Set an expiration date (recommended: 1 year)
3. Copy the key — it is shown only once

Or via direct DB update to extend an existing key's expiration:

```sql
UPDATE res_users_apikeys
SET expiration_date = '2027-06-09 00:00:00'
WHERE name = '<your-key-name>';
```

---

## 5. Verify the Integration

```bash
BASE="http://localhost:8069"    # or your Odoo public URL
KEY="<YOUR_API_KEY>"

# Health check (no auth required)
curl -s "$BASE/mcp/health"

# System info
curl -s -H "X-API-Key: $KEY" "$BASE/mcp/system/info"

# List exposed models
curl -s -H "X-API-Key: $KEY" "$BASE/mcp/models" | python3 -c "
import json,sys; d=json.load(sys.stdin)
models = d if isinstance(d,list) else d.get('models',[])
print(f'Exposed models: {len(models)}')
for m in models[:10]: print(' -', m.get('model') or m)
"
```

Expected output for a fully configured installation:

```
Exposed models: 190
 - account.move
 - account.payment
 - sale.order
 - hr.employee
 - ...
```

---

## 6. XML-RPC CRUD Operations

The `mcp_server` module exposes Odoo's standard XML-RPC interface under
`/mcp/xmlrpc/*`. Authentication uses the API key as the password parameter.

```python
import xmlrpc.client

BASE = "http://localhost:8069"
DB   = "odoo"
KEY  = "<YOUR_API_KEY>"

common = xmlrpc.client.ServerProxy(f"{BASE}/mcp/xmlrpc/common")
models = xmlrpc.client.ServerProxy(f"{BASE}/mcp/xmlrpc/object")

# Authenticate — returns uid
uid = common.authenticate(DB, "admin", KEY, {})

# Search open customer invoices
ids = models.execute_kw(DB, uid, KEY,
    "account.move", "search",
    [[["move_type", "=", "out_invoice"],
      ["state", "=", "posted"],
      ["payment_state", "!=", "paid"]]])

# Read invoice details
invoices = models.execute_kw(DB, uid, KEY,
    "account.move", "read", [ids],
    {"fields": ["name", "partner_id", "amount_total",
                "payment_state", "invoice_date_due"]})

for inv in invoices:
    print(inv["name"], inv["partner_id"][1], inv["amount_total"])
```

### Available Methods

| Method | Description |
|--------|-------------|
| `search` | Returns list of matching record IDs |
| `read` | Reads fields from a list of IDs |
| `search_read` | Combined search + read in one call |
| `search_count` | Counts matching records |
| `create` | Creates a new record, returns ID |
| `write` | Updates fields on a list of IDs |
| `unlink` | Deletes records by ID list |
| `fields_get` | Returns the model schema |

---

## 7. REST Endpoints Reference

| Endpoint | Auth | Description |
|----------|------|-------------|
| `GET /mcp/health` | None | Health check |
| `GET /mcp/system/info` | X-API-Key | Odoo version, DB, timezone |
| `GET /mcp/models` | X-API-Key | List all accessible models |
| `GET /mcp/models/{model}/access` | X-API-Key | Check permissions for a model |
| `POST /mcp/xmlrpc/common` | — | XML-RPC common endpoint |
| `POST /mcp/xmlrpc/object` | — | XML-RPC object endpoint |

Authentication header: `X-API-Key: <key>` (not `Authorization: Bearer`).

---

## 8. Exposed Models by Area

| Area | Models |
|------|--------|
| Accounting | `account.move`, `account.payment`, `account.account`, `account.journal`, `account.tax`, `account.payment.term`, `account.bank.statement` (+6) |
| Sales | `sale.order`, `sale.order.line` |
| Purchase | `purchase.order`, `purchase.order.line` |
| Inventory | `stock.picking`, `stock.move`, `stock.quant`, `stock.lot` (+6) |
| Products | `product.template`, `product.product`, `product.category` (+2) |
| CRM | `crm.lead`, `crm.stage`, `crm.team` |
| HR | `hr.employee`, `hr.leave`, `hr.attendance`, `hr.applicant`, `hr.expense` (+7) |
| Project | `project.project`, `project.task`, `project.milestone` (+2) |
| Marketing | `mailing.mailing`, `mailing.list`, `mailing.contact`, `mailing.trace` |
| Website | `website`, `website.page`, `blog.blog`, `blog.post` (+2) |
| Fleet | `fleet.vehicle`, `fleet.vehicle.model` (+2) |
| Maintenance | `maintenance.equipment`, `maintenance.request`, `maintenance.stage` |
| Survey | `survey.survey`, `survey.question`, `survey.user_input` (+1) |
| Events | `event.event`, `event.registration`, `event.stage` (+2) |
| eLearning | `slide.channel`, `slide.slide` |
| Payments | `payment.provider`, `payment.transaction` |

---

## Operational Notes

- **Many2one fields** return `[id, display_name]` — use the `id` when writing.
- **`move_type` values**: `out_invoice` (customer invoice), `in_invoice` (vendor bill), `out_refund`, `in_refund`.
- **Bulk updates**: use `write([id1, id2], {"field": value})` instead of N single calls.
- **Pagination**: always use `limit` and `offset` to avoid oversized responses.
- **Archiving**: use `active = False` instead of `unlink` for master data (accounts, warehouses, company).
- **Never delete**: chart of accounts, warehouse/location masters, or the company record.

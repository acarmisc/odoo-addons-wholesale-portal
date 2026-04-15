# Odoo 19 Reseller Wholesale Portal - Specification

## Project Overview
- **Project Name**: wholesale_portal
- **Type**: Odoo 19 Web Portal Module
- **Core Functionality**: Portal for reseller users to authenticate, select locations, create sale orders quickly, submit multiple SOs, and view order history
- **Target Users**: Reseller partners accessing Odoo via web portal

## Functional Specification

### 1. Authentication
- Use Odoo's native portal authentication (res.partner with portal flag)
- Reseller users log in via `/my` portal route
- Session management handled by Odoo web controller

### 2. Location Selection
- Dropdown selector showing locations linked to user's company partner
- Locations stored as child partners (address type) of the company
- Selection persists during session
- Required before creating orders

### 3. Quick Sale Order Creation
- **Form Fields**:
  - Consumer Reference (text, free-form)
  - Location (from dropdown - pre-selected)
- **Line Item Entry**:
  - Product picker (searchable dropdown)
  - Unit Price (auto-filled from product, editable)
  - Quantity (number input, min 1)
  - Add Row button for quick multi-line entry
  - Remove row button per line
- **Actions**:
  - "Save as Draft" - creates SO in "reseller draft" state
  - "Save & New" - creates SO and clears form for next
- **UX**: Clean form with inline editing, no page reloads

### 4. Multi-SO Submission
- List view of SOs in "reseller draft" status
- Checkbox multiselect
- "Submit Selected" action to change status to "sent"
- Confirmation dialog before submission

### 5. SO History
- Searchable/filterable list of all user's SOs
- Columns: SO Number, Date, Location, Total, Status
- Click to view SO details
- Filter by status, date range

## Technical Architecture

### Module Structure
```
wholesale_portal/
├── __init__.py
├── __manifest__.py
├── controllers/
│   ├── __init__.py
│   └── portal.py
├── models/
│   ├── __init__.py
│   ├── sale_order.py
│   └── res_partner.py
├── views/
│   ├── portal_templates.xml
│   └── sale_order_views.xml
├── security/
│   └── ir.model.access.csv
└── static/
    └── src/
        js/
            portal.js
```

### Models
1. **sale.order**: Add `reseller_draft` state, portal access rules
2. **res.partner**: Add `is_location` boolean, link to company

### Controllers
- `/my/portal` - Main dashboard
- `/my/location/select` - Location selection POST
- `/my/orders` - Order list/history
- `/my/orders/create` - Quick create form
- `/my/orders/submit` - Multi-submit action

### Access Rights
- Portal group: `portals/reseller`
- Read/Create on sale.order (own records)
- Read on product.product

## Acceptance Criteria
1. ✓ Reseller can log in via portal
2. ✓ Location dropdown shows only company's locations
3. ✓ Can create SO with multiple lines in < 30 seconds
4. ✓ Can select and submit 5+ SOs at once
5. ✓ SO history shows all orders with correct status
6. ✓ Mobile-responsive design

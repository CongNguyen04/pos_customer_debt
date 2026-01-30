# POS Customer Debt Management

**Author:** Connecta  
**Website:** [https://connecta.vn](https://connecta.vn)  
**Version:** 19.0.1.0.0  
**License:** LGPL-3

---

## Overview

The **POS Customer Debt Management** module restructures the debt settlement workflow in Odoo Point of Sale.

Instead of requiring cashiers to handle debt payments directly within the active POS session, this module **shifts the debt settlement process to the Odoo Backend**. This ensures that cashiers can focus on selling, while accountants or POS Managers handle the collection of outstanding debts via a dedicated interface.

## Key Features

* ✅ **Backend Debt Settlement:** Settle customer debts directly from the POS backend views (Form view), without opening a POS Session.
* ✅ **Dedicated Debt Menus:** Adds a new "Order Debt" menu in Point of Sale with two distinct workflows:
    * **Settle Orders:** For standard POS orders with outstanding balances.
    * **Settle Order Invoices:** For POS orders that have been invoiced but remain unpaid.
* ✅ **Partial Payment Support:** Allows registering partial payments against a debt order. The system tracks the remaining due amount automatically.
* ✅ **Smart Payment Wizard:** A user-friendly pop-up dialog to select the payment journal, enter the amount, and confirm payment.
* ✅ **Access Control / Separation of Duties:**
    * **Cashiers:** Can sell items on credit (create debt).
    * **POS Managers:** Have exclusive access to the Debt Management menus to view and settle debts.

---

## Workflow Description

### 1. The Problem
By default, settling a customer's debt often requires the cashier to find the customer and process payment inside a running POS session. This can be time-consuming and mixes cash collection duties with debt management duties.

### 2. The Solution
This module introduces a separate workflow:
1.  **Sell on Credit:** The cashier creates an order with a "Customer Debt" or "Pay Later" option in the POS.
2.  **Manage in Backend:** The POS Manager accesses the **Point of Sale > Order Debt** menu.
3.  **Process Payment:** The Manager selects the unpaid order and clicks the **"Settle Order Debt"** button.

---

## Screenshots & User Guide

### 1. Debt Management Menu
A new menu **Order Debt** allows Managers to filter and view all outstanding transactions.
* **Settle Orders:** Lists regular POS orders with debt.
* **Settle Order Invoices:** Lists POS orders that generated an invoice.

![Debt Menus](static/description/menu_overview.png)
*(Screenshot: Shows the "Order Debt" menu with sub-menus)*

### 2. Debt List View
Easily track who owes money, the total amount, and the current debt balance.

![List View](static/description/debt_list.png)
*(Screenshot: List of orders with Customer, Debt Amount, and Payment Status)*

### 3. Settle Debt Workflow
Inside a specific order, a prominent **"Settle Order Debt"** button is available for authorized users.

![Order Detail](static/description/settle_button.png)
*(Screenshot: POS Order form view showing the "Settle Order Debt" button)*

### 4. Payment Wizard
Clicking the button opens a dialog. You can:
* View the current Debt Amount.
* Select the **Payment Method** (Bank, Cash, etc.).
* Enter the **Payment Amount** (supports partial payment).
* Add notes.

![Payment Wizard](static/description/payment_dialog.png)
*(Screenshot: The "Settle Debt Payment" popup dialog)*

---

## Configuration & Permissions

* **Dependencies:**
    * `point_of_sale`
    * `pos_settle_due`
    * `contacts`
* **Permissions:**
    * The "Order Debt" menus and the "Settle Order Debt" button are visible only to users with **Point of Sale / Administrator** rights. Regular POS Users (Cashiers) will not see these options in the backend.

---

## Technical Support

For support or customization requests, please contact **Connecta**.
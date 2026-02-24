from odoo import models, fields, api, _
from odoo.exceptions import UserError
import logging

_logger = logging.getLogger(__name__)

class PosSettleDebtWizard(models.TransientModel):
    _name = "pos.settle.debt.wizard"
    _description = "Settle Debt Payment Wizard"

    order_id = fields.Many2one(
        "pos.order", string="Order", required=True, readonly=True
    )
    partner_id = fields.Many2one(
        "res.partner", string="Customer", related="order_id.partner_id", readonly=True
    )
    debt_amount = fields.Monetary(
        string="Debt Amount", compute="_compute_debt_amount", readonly=True
    )
    payment_method_id = fields.Many2one(
        "pos.payment.method",
        string="Payment Method",
        required=True,
        domain="[('id', 'in', available_payment_method_ids)]",
    )
    available_payment_method_ids = fields.Many2many(
        "pos.payment.method", compute="_compute_available_payment_methods"
    )
    payment_amount = fields.Monetary(string="Payment Amount", required=True)
    currency_id = fields.Many2one(
        "res.currency", related="order_id.currency_id", readonly=True
    )
    notes = fields.Text(string="Notes")
    invoice = fields.Boolean(string="To invoice", default=False)
    config_id = fields.Many2one(
        "pos.config", related="order_id.config_id", readonly=True
    )
    config_settle_ids = fields.Many2one(
        "pos.config",
        required=True,
        string="POS Settle",
        domain="[('id', 'in', available_config_settle_ids)]",
    )
    available_config_settle_ids = fields.Many2many(
        "pos.config", compute="_compute_config_ids_settle"
    )

    @api.depends("order_id", "config_id")
    def _compute_config_ids_settle(self):
        for record in self:
            _logger.info(f"record: {record}")
            config_settle_ids = record.config_id.config_settle_ids
            if config_settle_ids:
                record.available_config_settle_ids = config_settle_ids
            else:
                config_settle_ids = (
                    self.env["pos.config"]
                    .sudo()
                    .search(
                        [
                            ("company_id", "=", self.env.company.id),
                            ("is_pos_payment_settle", "=", True),
                        ],
                    )
                )
                record.available_config_settle_ids = config_settle_ids

    @api.depends("order_id", "config_id")
    def _compute_available_payment_methods(self):
        for wizard in self:
            if wizard.config_id:
                # Lọc payment methods, loại trừ "pay_later"
                wizard.available_payment_method_ids = (
                    wizard.config_id.payment_method_ids.filtered(
                        lambda pm: pm.type != "pay_later"
                    )
                )
            else:
                wizard.available_payment_method_ids = False

    @api.depends("order_id")
    def _compute_debt_amount(self):
        settle_source = self._get_settle_source()
        for wizard in self:
            if settle_source == "pos_order_debt":
                wizard.debt_amount = wizard.order_id.customer_due_total
            else:
                account_move = wizard.order_id.account_move
                if not account_move:
                    raise UserError("Not Account move in Wizard compute debt amount")
                wizard.debt_amount = account_move.pos_amount_unsettled

    @api.onchange("order_id")
    def _onchange_order_id(self):
        settle_source = self._get_settle_source()
        order_id = self.order_id
        if not order_id:
            raise UserError("Not order in Settle Debt Wizard")

        if settle_source == "pos_order_debt":
            self.payment_amount = self.order_id.customer_due_total
        else:
            account_move = self.order_id.account_move
            if not account_move:
                raise UserError("Not account move in Settle Debt Wizard")
            self.payment_amount = account_move.pos_amount_unsettled

    def action_settle_payment(self):
        """Tạo order mới để settle debt giống như trong POS"""
        self.ensure_one()
        settle_source = self._get_settle_source()
        if self.payment_amount <= 0:
            raise UserError(_("Payment amount must be greater than 0."))

        if self.payment_amount > self.debt_amount:
            raise UserError(_("Payment amount cannot exceed debt amount."))

        # Tạo order mới để settle debt
        new_order = self._create_settle_order()
        settle_order = self.order_id
        if not settle_order:
            raise UserError("Not order settle in action settle payment")
        if settle_source == "pos_order_debt":
            customer_due_total = settle_order.customer_due_total
            if customer_due_total == 0.0:
                settle_order.write({"payment_status": "fully_paid"})
            else:
                settle_order.write({"payment_status": "partial_payment"})
        else:
            pos_amount_unsettled_invoice = settle_order.pos_amount_unsettled_invoice
            if pos_amount_unsettled_invoice == 0.0:
                settle_order.write({"payment_status": "fully_paid"})
            else:
                settle_order.write({"payment_status": "partial_payment"})

        return {
            "type": "ir.actions.client",
            "tag": "display_notification",
            "params": {
                "title": _("Success"),
                "message": _("Debt payment has been recorded. Order: %s")
                % new_order.name,
                "type": "success",
                "next": {
                    "type": "ir.actions.act_window",
                    "res_model": "pos.order",
                    "res_id": new_order.id,
                    "views": [[False, "form"]],
                    "target": "current",
                },
            },
        }

    def _create_settle_order(self):
        """Tạo order mới để ghi nhận thanh toán debt"""
        settle_source = self._get_settle_source()
        # Tìm session đang mở của config
        config_settle = self.config_settle_ids
        if not config_settle:
            session = self.env["pos.session"].search(
                [("config_id", "=", self.config_id.id), ("state", "=", "opened")],
                limit=1,
            )
        else:
            _logger.info(f"Config settle {self.config_settle_ids}")

        payment_method_later = (
            self.env["pos.payment.method"]
            .search(
                [
                    ("id", "in", self.config_id.payment_method_ids.ids),
                ]
            )
            .filtered(lambda p: p.type == "pay_later")
        )
        method_later = None
        if len(payment_method_later) > 1:
            method_later = payment_method_later[1]
        else:
            method_later = payment_method_later

        if not session:
            raise UserError(
                _(
                    "No open POS session found for this configuration. Please open a session first."
                )
            )

        # Tạo order mới
        order_vals = {
            "session_id": session.id,
            "config_id": self.config_id.id,
            "partner_id": self.partner_id.id,
            "pricelist_id": self.partner_id.property_product_pricelist.id,
            "fiscal_position_id": (
                self.partner_id.property_account_position_id.id
                if self.partner_id.property_account_position_id
                else False
            ),
            "internal_note": "",
            "amount_tax": 0.0,
            "amount_total": 0.0,
            "amount_paid": 0.0,
            "amount_return": 0.0,
        }

        new_order = self.env["pos.order"].create(order_vals)

        # Thêm order line cho settle debt product
        settle_product = (
            self.config_id.settle_due_product_id
            if not self.invoice
            else self.config_id.settle_invoice_product_id
        )
        if not settle_product:
            raise UserError(_("Settle due product is not configured in POS settings."))

        full_product_name = (
            _("Settlement for %s") % self.order_id.name
            if settle_source == "pos_order_debt"
            else self.order_id.account_move.name
        )

        orderline_vals = {
            "order_id": new_order.id,
            "product_id": settle_product.id,
            "price_unit": self.payment_amount,
            "qty": 0,
            "tax_ids": [(6, 0, [])],
            "full_product_name": full_product_name or "",
            "price_subtotal": 0.0,
            "price_subtotal_incl": 0.0,
            "settled_order_id": (
                self.order_id.id if settle_source == "pos_order_debt" else False
            ),
            "settled_invoice_id": (
                False
                if settle_source == "pos_order_debt"
                else self.order_id.account_move.id
            ),
        }

        new_order_line = self.env["pos.order.line"].create(orderline_vals)

        order_old_vals = {
            # "customer_due_total": self.order_id.customer_due_total,
            # "init_customer_due_total": self.order_id.init_customer_due_total,
            "settled_order_line_ids": [(4, new_order_line.id)],
            "settled_orders_count": len(self.order_id.settled_order_line_ids),
            "commercial_partner_id": self.partner_id,
        }
        if settle_source == "pos_order_debt":
            # update order old
            self.order_id.write(order_old_vals)
        else:
            self.order_id.write(order_old_vals)
            account_move = self.order_id.account_move
            if not account_move:
                raise UserError("Not account move in create order wizard")
            account_move.sudo().write(
                {
                    "pos_order_line_ids": [(4, new_order_line.id)],
                    "pos_amount_unsettled": 0.0,
                }
            )

        # Thêm payment line 1
        payment_vals = {
            "pos_order_id": new_order.id,
            "payment_method_id": self.payment_method_id.id,
            "amount": self.payment_amount,
        }

        self.env["pos.payment"].create(payment_vals)

        # Thêm payment line 2
        payment_vals_2 = {
            "pos_order_id": new_order.id,
            "payment_method_id": method_later.id,
            "amount": -self.payment_amount,
        }

        self.env["pos.payment"].create(payment_vals_2)

        # Validate order
        new_order.action_pos_order_paid()
        if self.invoice:
            new_order.action_pos_order_invoice()

        return new_order

    def _get_settle_source(self):
        context = self.env.context
        if not context:
            raise UserError(f"Not context Pos settle debt Wizard")

        settle_source = context.get("settle_source", "")
        if not settle_source:
            raise UserError(f"Not settle source Pos settle debt Wizard")
        return settle_source

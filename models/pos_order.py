from odoo import models, fields, api, _
from odoo.exceptions import UserError, ValidationError
import logging

_logger = logging.getLogger(__name__)


class PosOrder(models.Model):
    _inherit = "pos.order"

    show_settle_button = fields.Boolean(
        compute="_compute_show_settle_button", store=False, index=True
    )
    payment_status = fields.Selection(
        [
            ("unpaid", "Unpaid"),
            ("partial_payment", "Partial Payment"),
            ("fully_paid", "Fully Paid"),
        ],
        compute="_compute_payment_status",
        string="Payment Status",
        index=True,
        store=True
    )
    name_invoice = fields.Char(related='account_move.name',readonly=False, string="Number")
    invoice_date_due = fields.Date(related='account_move.invoice_date_due',readonly=False, string='Due date')
    amount_total_invoice = fields.Monetary(related='account_move.amount_total',readonly=False, string='Amount total invoice')
    pos_amount_unsettled_invoice = fields.Monetary(related='account_move.pos_amount_unsettled',readonly=False, string='Due')
    customer_due_total = fields.Monetary(string="Total due customer", compute="_compute_customer_due_total", store=True, currency_field="currency_id", tracking=True)

    @api.depends(
        "account_move",
        "account_move.payment_state",
        "account_move.pos_amount_unsettled",
    )
    def _compute_show_settle_button(self):
        for record in self:
            record.show_settle_button = (
                record.account_move
                and record.account_move.payment_state == "not_paid"
                and record.account_move.pos_amount_unsettled > 0
            )

    @api.depends(
        "account_move",
        "account_move.payment_state",
        "account_move.pos_amount_unsettled",
    )
    def _compute_payment_status(self):
        for record in self:
            settled_order_id = record.lines.filtered(lambda l: l.settled_order_id)
            if settled_order_id:
                _logger.warning(f'Record settle payment not set payment status')
                continue
            payment_ids = record.payment_ids
            if not payment_ids:
                raise UserError('Not payment id in compute payment status in model pos order')
            payment_method_id = payment_ids.payment_method_id
            if not payment_method_id:
                raise UserError('Not payment method id in compute payment status in model pos order')
            payment_method_id_filtered = payment_method_id.filtered(lambda pm: not pm.journal_id)
            if not payment_method_id_filtered:
                _logger.warning(f'Not payment method pay_later')
                continue
            journal_id = payment_method_id_filtered.journal_id
            if not record.payment_status:            
                record._update_payment_status_unpaid(record, journal_id)

    def _update_payment_status_unpaid(self, record, journal_id):
        _logger.info(f"{record}")
        if not journal_id:
            record.payment_status = 'unpaid'

    def action_settle_debt_payment(self):
        """Mở wizard để settle debt"""
        self.ensure_one()
        context = self.env.context
        settle_source = None
        config_settle_ids  = self.env["pos.config"].sudo().search(
            [
                ("company_id", "=", self.env.company.id),
                ("is_pos_payment_settle", "=", True),
            ],
        )
        if context:
            settle_source = context.get("settle_source", "")
        if not settle_source:
            raise UserError(_("This context not settle source"))
        if settle_source == "pos_order_debt":
            if self.customer_due_total <= 0:
                raise UserError(_("This order has no outstanding debt."))
        if not config_settle_ids:
            raise ValidationError(_("POS settlement configuration is required."))

        return {
            "name": _("Settle Debt Payment"),
            "type": "ir.actions.act_window",
            "res_model": "pos.settle.debt.wizard",
            "view_mode": "form",
            "target": "new",
            "context": {
                "default_order_id": self.id,
                "default_payment_amount": self.customer_due_total,
                "settle_source": settle_source,
            },
        }

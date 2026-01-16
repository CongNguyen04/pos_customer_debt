from odoo import models, fields, api, _
from odoo.exceptions import UserError

class PosOrder(models.Model):
    _inherit = "pos.order"

    show_settle_button = fields.Boolean(
        compute="_compute_show_settle_button", store=False, index=True
    )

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

    def action_settle_debt_payment(self):
        """Mở wizard để settle debt"""
        self.ensure_one()
        context = self.env.context
        settle_source = None
        if context:
            settle_source = context.get("settle_source", "")
        if not settle_source:
            raise UserError(_("This context not settle source"))
        if settle_source == 'pos_order_debt':
            if self.customer_due_total <= 0:
                raise UserError(_("This order has no outstanding debt."))

        return {
            "name": _("Settle Debt Payment"),
            "type": "ir.actions.act_window",
            "res_model": "pos.settle.debt.wizard",
            "view_mode": "form",
            "target": "new",
            "context": {
                "default_order_id": self.id,
                "default_payment_amount": self.customer_due_total,
                'settle_source': settle_source
            },
        }
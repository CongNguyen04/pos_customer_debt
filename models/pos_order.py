from odoo import models, fields, api

class PosOrder(models.Model):
    _inherit = 'pos.order'

    customer_due_total = fields.Monetary(
        string='Total Due',
        compute='_compute_customer_due_total',
        store=True,
        currency_field='currency_id'
    )

    @api.depends('amount_total', 'account_move', 'account_move.payment_state')
    def _compute_customer_due_total(self):
        for order in self:
            if order.account_move:
                order.customer_due_total = order.account_move.amount_residual
            else:
                order.customer_due_total = 0
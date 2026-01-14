from odoo import models, fields, api, _
from odoo.exceptions import UserError

class PosOrder(models.Model):
    _inherit = 'pos.order'

    def action_settle_debt_payment(self):
        """Mở wizard để settle debt"""
        self.ensure_one()
        
        if self.customer_due_total <= 0:
            raise UserError(_("This order has no outstanding debt."))
        
        return {
            'name': _('Settle Debt Payment'),
            'type': 'ir.actions.act_window',
            'res_model': 'pos.settle.debt.wizard',
            'view_mode': 'form',
            'target': 'new',
            'context': {
                'default_order_id': self.id,
                'default_payment_amount': self.customer_due_total,
            }
        }
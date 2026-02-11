# -*- coding: utf-8 -*-
from odoo import _, api, fields, models
from odoo.exceptions import UserError

class SettleActionHistory(models.Model):
    _name = "settle.action.history"
    _description = "Settle Action History"
    _order = "execution_date desc"
    _rec_name = "display_name"

    display_name = fields.Char(
        'Tên', 
        compute='_compute_display_name',
        store=True
    )
    
    config_id = fields.Many2one(
        'settle.configuration',
        string='Cấu hình',
        required=True,
        ondelete='cascade',
        index=True
    )
    
    pos_config_id = fields.Many2one(
        'pos.config',
        string='Point of Sale',
        related='config_id.pos_config_id',
        store=True,
        readonly=True
    )
    
    action_type = fields.Selection(
        [
            ('close_session', 'Đóng phiên'),
            ('open_session', 'Mở phiên'),
            ('close_and_open', 'Đóng & Mở phiên'),
        ],
        string='Loại hành động',
        required=True
    )
    
    execution_date = fields.Datetime(
        'Thời gian thực thi',
        required=True,
        default=fields.Datetime.now,
        index=True
    )
    
    status = fields.Selection(
        [
            ('success', 'Thành công'),
            ('partial', 'Một phần thành công'),
            ('failed', 'Thất bại'),
        ],
        string='Trạng thái',
        required=True,
        default='success'
    )
    
    # Thông tin về session bị đóng
    closed_session_id = fields.Many2one(
        'pos.session',
        string='Phiên đã đóng',
        ondelete='set null'
    )
    closed_session_name = fields.Char(
        'Tên phiên đã đóng',
        help='Lưu tên để tham khảo sau khi session bị xóa'
    )
    close_success = fields.Boolean(
        'Đóng thành công',
        default=False
    )
    close_error = fields.Text('Lỗi khi đóng')
    
    # Thông tin về session được mở
    opened_session_id = fields.Many2one(
        'pos.session',
        string='Phiên đã mở',
        ondelete='set null'
    )
    opened_session_name = fields.Char(
        'Tên phiên đã mở',
        help='Lưu tên để tham khảo sau khi session bị xóa'
    )
    open_success = fields.Boolean(
        'Mở thành công',
        default=False
    )
    open_error = fields.Text('Lỗi khi mở')
    
    # Thông tin bổ sung
    execution_mode = fields.Selection(
        [
            ('auto', 'Tự động (Cron)'),
            ('manual', 'Thủ công'),
        ],
        string='Chế độ thực thi',
        default='auto',
        required=True
    )
    
    executed_by = fields.Many2one(
        'res.users',
        string='Thực thi bởi',
        default=lambda self: self.env.user,
        required=True
    )
    
    duration_seconds = fields.Float(
        'Thời gian thực thi (giây)',
        digits=(10, 2),
        help='Tổng thời gian để hoàn thành tác vụ'
    )
    
    error_message = fields.Text(
        'Thông báo lỗi',
        help='Chi tiết lỗi nếu có'
    )
    
    notes = fields.Text(
        'Ghi chú',
        help='Ghi chú bổ sung về lần thực thi'
    )
    
    # Thống kê phiên
    orders_count = fields.Integer(
        'Số đơn hàng',
        help='Số đơn hàng trong phiên bị đóng'
    )
    total_amount = fields.Monetary(
        'Tổng tiền',
        currency_field='currency_id',
        help='Tổng tiền của phiên bị đóng'
    )
    
    currency_id = fields.Many2one(
        'res.currency',
        string='Tiền tệ',
        related='config_id.company_id.currency_id',
        readonly=True
    )
    
    company_id = fields.Many2one(
        'res.company',
        string='Công ty',
        related='config_id.company_id',
        store=True,
        readonly=True
    )
    
    @api.depends('config_id.name', 'execution_date', 'action_type')
    def _compute_display_name(self):
        for record in self:
            action_label = dict(
                self._fields['action_type']._description_selection(self.env)
            ).get(record.action_type, '')
            record.display_name = f"{record.config_id.name} - {action_label} - {record.execution_date}"
    
    def action_view_closed_session(self):
        """Xem phiên đã đóng"""
        self.ensure_one()
        if not self.closed_session_id:
            raise UserError(_('Không tìm thấy phiên đã đóng'))
        
        return {
            'type': 'ir.actions.act_window',
            'name': _('Phiên đã đóng'),
            'res_model': 'pos.session',
            'res_id': self.closed_session_id.id,
            'view_mode': 'form',
            'target': 'current',
        }
    
    def action_view_opened_session(self):
        """Xem phiên đã mở"""
        self.ensure_one()
        if not self.opened_session_id:
            raise UserError(_('Không tìm thấy phiên đã mở'))
        
        return {
            'type': 'ir.actions.act_window',
            'name': _('Phiên đã mở'),
            'res_model': 'pos.session',
            'res_id': self.opened_session_id.id,
            'view_mode': 'form',
            'target': 'current',
        }
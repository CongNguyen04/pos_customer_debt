# -*- coding: utf-8 -*-
from odoo import _, api, fields, models, tools
from typing import Dict, Any
from odoo.exceptions import UserError, ValidationError
from datetime import datetime, timedelta
import calendar
import logging
import pytz

_logger = logging.getLogger(__name__)

class SettleConfiguration(models.Model):
    _name = "settle.configuration"
    _inherit = ["mail.thread", "mail.activity.mixin"]
    _description = "Settle Configuration"

    name = fields.Char("Tên cấu hình", required=True, tracking=True)
    active = fields.Boolean("Kích hoạt", default=True, tracking=True)
    state = fields.Selection(
        [
            ('draft', 'Nháp'),
            ('active', 'Đang hoạt động'),
            ('paused', 'Tạm dừng'),
        ],
        default='draft',
        string='Trạng thái',
        tracking=True,
        help="Trạng thái của lịch trình tự động"
    )
    user_id = fields.Many2one(
        'res.users',
        string='Người dùng mở phiên',
        default=lambda self: self.env.user,
        required=True,
        tracking=True,
        help="Người dùng sẽ được gán cho phiên POS mới khi mở tự động"
    )
    pos_config_id = fields.Many2one(
        "pos.config",
        string="Point of Sale",
        required=True,
        tracking=True,
        help="Máy POS sẽ được đóng/mở tự động"
    )
    action_type = fields.Selection(
        [
            ('close_session', 'Đóng phiên'),
            ('open_session', 'Mở phiên'),
            ('close_and_open', 'Đóng phiên cũ & Mở phiên mới'),
        ],
        string="Loại hành động",
        required=True,
        default='close_session',
        tracking=True,
        help="Hành động sẽ được thực hiện tự động"
    )
    auto_validate_session = fields.Boolean(
        'Tự động xác nhận phiên khi đóng',
        default=False,
        tracking=True,
        help="Tự động post entries và hoàn thành việc đóng phiên mà không cần duyệt thủ công"
    )
    delay_between_actions = fields.Integer(
        'Khoảng cách giữa đóng và mở (phút)', 
        default=5,
        tracking=True,
        help="Thời gian chờ giữa đóng phiên cũ và mở phiên mới (chỉ áp dụng cho 'Đóng & Mở')"
    )
    backup_frequency = fields.Selection(
        [
            ("hourly", "Theo giờ"),
            ("daily", "Hàng ngày"),
            ("weekly", "Hàng tuần"),
            ("monthly", "Hàng tháng"),
        ],
        default="daily",
        required=True,
        string="Tần suất thực thi",
        tracking=True,
        help="Tần suất chạy tác vụ tự động"
    )
    backup_hour = fields.Integer(
        "Giờ thực thi (0-23)", 
        default=2, 
        tracking=True,
        help="Giờ chạy tác vụ (định dạng 24 giờ)"
    )
    backup_minute = fields.Integer(
        "Phút thực thi (0-59)", 
        default=0,
        tracking=True,
        help="Phút chạy tác vụ"
    )
    backup_weekday = fields.Selection(
        [
            ("0", "Thứ Hai"),
            ("1", "Thứ Ba"),
            ("2", "Thứ Tư"),
            ("3", "Thứ Năm"),
            ("4", "Thứ Sáu"),
            ("5", "Thứ Bảy"),
            ("6", "Chủ Nhật"),
        ],
        string="Ngày trong tuần",
        default="6",
        tracking=True,
        help="Ngày trong tuần để chạy tác vụ (cho lịch hàng tuần)"
    )
    backup_day_of_month = fields.Integer(
        "Ngày trong tháng", 
        default=1,
        tracking=True,
        help="Ngày trong tháng để chạy tác vụ (1-31, cho lịch hàng tháng)"
    )
    cron_id = fields.Many2one(
        "ir.cron", 
        string="Tác vụ định kỳ", 
        readonly=True, 
        ondelete="set null",
        help="Cron job được tạo tự động cho lịch trình này"
    )
    next_backup_date = fields.Datetime(
        "Lần chạy tiếp theo", 
        related="cron_id.nextcall", 
        readonly=True,
        help="Thời gian dự kiến chạy tác vụ tiếp theo"
    )
    last_run_date = fields.Datetime(
        'Lần chạy cuối', 
        readonly=True,
        help="Thời gian thực thi lần cuối cùng"
    )
    last_run_status = fields.Selection(
        [
            ('success', 'Thành công'),
            ('failed', 'Thất bại'),
        ],
        string='Trạng thái lần chạy cuối',
        readonly=True,
        help="Kết quả của lần thực thi cuối cùng"
    )
    last_error_message = fields.Text(
        'Lỗi lần chạy cuối', 
        readonly=True,
        help="Chi tiết lỗi nếu lần chạy cuối thất bại"
    )
    total_executions = fields.Integer(
        'Tổng số lần thực thi',
        default=0,
        readonly=True,
        help="Tổng số lần tác vụ đã được thực thi"
    )
    success_count = fields.Integer(
        'Số lần thành công',
        default=0,
        readonly=True,
        help="Số lần thực thi thành công"
    )
    failed_count = fields.Integer(
        'Số lần thất bại',
        default=0,
        readonly=True,
        help="Số lần thực thi thất bại"
    )
    success_rate = fields.Float(
        'Tỷ lệ thành công (%)',
        compute='_compute_success_rate',
        store=True,
        help="Phần trăm thực thi thành công"
    )
    notify_on_success = fields.Boolean(
        'Thông báo khi thành công', 
        default=False,
        help="Gửi thông báo khi tác vụ thực thi thành công"
    )
    notify_on_error = fields.Boolean(
        'Thông báo khi lỗi', 
        default=True,
        help="Gửi thông báo khi tác vụ thực thi thất bại"
    )
    notify_user_ids = fields.Many2many(
        'res.users',
        'settle_config_notify_user_rel',
        'config_id',
        'user_id',
        string='Người nhận thông báo',
        help="Danh sách người dùng sẽ nhận thông báo"
    )
    skip_if_no_session = fields.Boolean(
        'Bỏ qua nếu không có phiên',
        default=True,
        help="Không báo lỗi nếu không tìm thấy phiên để đóng"
    )
    skip_if_session_exists = fields.Boolean(
        'Bỏ qua nếu đã có phiên mở',
        default=True,
        help="Không báo lỗi nếu đã có phiên đang mở khi cố gắng mở phiên mới"
    )
    check_orders_before_close = fields.Boolean(
        'Kiểm tra đơn hàng trước khi đóng',
        default=True,
        help="Kiểm tra xem có đơn hàng nháp/chưa thanh toán trước khi đóng phiên"
    )
    company_id = fields.Many2one(
        'res.company',
        string='Công ty',
        default=lambda self: self.env.company,
        required=True,
    )
    
    # Computed Fields
    @api.depends('success_count', 'total_executions')
    def _compute_success_rate(self):
        for record in self:
            if record.total_executions > 0:
                record.success_rate = (record.success_count / record.total_executions) * 100
            else:
                record.success_rate = 0.0

    # Constraints
    @api.constrains("backup_hour")
    def _check_backup_hour(self) -> None:
        for record in self:
            if record.backup_frequency != 'hourly' and not (0 <= record.backup_hour <= 23):
                raise ValidationError(_("Giờ thực thi phải từ 0 đến 23"))

    @api.constrains("backup_minute")
    def _check_backup_minute(self) -> None:
        for record in self:
            if not (0 <= record.backup_minute <= 59):
                raise ValidationError(_("Phút thực thi phải từ 0 đến 59"))

    @api.constrains("backup_day_of_month")
    def _check_backup_day_of_month(self) -> None:
        for record in self:
            if record.backup_frequency == 'monthly' and not (1 <= record.backup_day_of_month <= 31):
                raise ValidationError(_("Ngày trong tháng phải từ 1 đến 31"))
    
    @api.constrains('delay_between_actions')
    def _check_delay_between_actions(self):
        for record in self:
            if record.action_type == 'close_and_open' and record.delay_between_actions < 0:
                raise ValidationError(_("Khoảng cách giữa đóng và mở phải >= 0"))
    
    @api.constrains('pos_config_id', 'active')
    def _check_unique_active_config(self):
        """Đảm bảo chỉ có 1 config active cho mỗi POS"""
        for record in self:
            if record.active and record.state == 'active':
                existing = self.search([
                    ('id', '!=', record.id),
                    ('pos_config_id', '=', record.pos_config_id.id),
                    ('state', '=', 'active'),
                    ('active', '=', True),
                ])
                if existing:
                    raise ValidationError(
                        _("Đã có một cấu hình đang hoạt động cho POS '%s'. "
                          "Vui lòng tạm dừng hoặc xóa cấu hình cũ trước.") % record.pos_config_id.name
                    )

    @api.onchange('delay_between_actions')
    def onchange_delay_between_actions(self):
        if self.delay_between_actions == 0 or not self.delay_between_actions:
            cron = self.env['ir.cron'].sudo().search([('name', 'ilike', 'Delayed Open Session')]) 
            if cron.exists():
                cron.sudo().write({
                    'active': False
                })

    def unlink(self) -> bool:
        crons_to_delete = self.mapped("cron_id").filtered(lambda c: c.exists())
        if crons_to_delete:
            _logger.info(
                "Deleting %d cron job(s) for config(s): %s",
                len(crons_to_delete),
                ", ".join(self.mapped("name")),
            )
            crons_to_delete.sudo().unlink()
        return super().unlink()

    def write(self, vals: Dict[str, Any]) -> bool:
        """Sync cron job state when config is modified."""
        res = super().write(vals)

        for record in self:
            if not record.cron_id or not record.cron_id.exists():
                continue

            cron_updates = {}
            if "active" in vals:
                cron_updates["active"] = vals["active"]
                _logger.info(
                    "Cron job for '%s' %s",
                    record.name,
                    "activated" if vals["active"] else "deactivated",
                )

            if "name" in vals:
                cron_updates["name"] = f"Auto Settle: {record.name}"

            if cron_updates:
                record.cron_id.sudo().write(cron_updates)

        return res

    def action_create_schedule(self):
        """Tạo cron job tự động"""
        for record in self:
            if record.cron_id:
                raise UserError(_('Lịch trình đã tồn tại. Vui lòng xóa lịch cũ trước.'))
            
            nextcall = record._calculate_next_call()
            
            cron_vals = {
                'name': f'Auto Settle: {record.name}',
                'model_id': self.env.ref('pos_customer_debt.model_settle_configuration').id,
                'state': 'code',
                'code': f'model.browse({record.id})._execute_settle_action()',
                'interval_number': record._get_interval_number(),
                'interval_type': record._get_interval_type(),
                'active': True,
                'nextcall': nextcall,
                'user_id': record.user_id.id,
            }
            
            cron = self.env['ir.cron'].sudo().create(cron_vals)
            record.write({
                'cron_id': cron.id,
                'state': 'active',
            })
            
            record.message_post(
                body=_('Đã tạo lịch trình tự động. Lần chạy tiếp theo: %s') % nextcall
            )

    def action_update_schedule(self):
        """Cập nhật cron job"""
        for record in self:
            if not record.cron_id:
                raise UserError(_('Chưa có lịch trình. Vui lòng tạo lịch mới.'))
            
            nextcall = record._calculate_next_call()
            
            record.cron_id.sudo().write({
                'name': f'Auto Settle: {record.name}',
                'interval_number': record._get_interval_number(),
                'interval_type': record._get_interval_type(),
                'nextcall': nextcall,
                'user_id': record.user_id.id,
                'code': f'model.browse({record.id})._execute_settle_action()',
            })
            
            record.message_post(
                body=_('Đã cập nhật lịch trình. Lần chạy tiếp theo: %s') % nextcall
            )

    def action_delete_schedule(self):
        """Xóa cron job"""
        for record in self:
            if record.cron_id:
                record.cron_id.sudo().unlink()
                record.write({'state': 'draft'})
                record.message_post(body=_('Đã xóa lịch trình tự động'))

    def action_pause_schedule(self):
        """Tạm dừng cron job"""
        for record in self:
            if record.cron_id:
                record.cron_id.sudo().write({'active': False})
                record.write({'state': 'paused'})
                record.message_post(body=_('Đã tạm dừng lịch trình'))

    def action_resume_schedule(self):
        """Tiếp tục cron job"""
        for record in self:
            if record.cron_id:
                record.cron_id.sudo().write({'active': True})
                record.write({'state': 'active'})
                record.message_post(body=_('Đã tiếp tục lịch trình'))
    
    def action_run_now(self):
        """Chạy ngay tác vụ (không đợi lịch)"""
        self.ensure_one()
        try:
            self._execute_settle_action()
            return {
                'type': 'ir.actions.client',
                'tag': 'display_notification',
                'params': {
                    'title': _('Thành công'),
                    'message': _('Tác vụ đã được thực thi thành công'),
                    'type': 'success',
                    'sticky': False,
                }
            }
        except Exception as e:
            return {
                'type': 'ir.actions.client',
                'tag': 'display_notification',
                'params': {
                    'title': _('Lỗi'),
                    'message': str(e),
                    'type': 'danger',
                    'sticky': True,
                }
            }

    def _execute_settle_action(self):
        """Method được gọi bởi cron job"""
        self.ensure_one()
        
        try:
            _logger.info(f'Bắt đầu thực thi settle action cho config: {self.name}')
            
            if self.action_type == 'close_session':
                self._close_pos_session()
            elif self.action_type == 'open_session':
                self._open_pos_session()
            elif self.action_type == 'close_and_open':
                result = self._close_pos_session()
                if result and result.get('state','') == 'not_open_session':
                    self._open_pos_session()
                else:
                    if self.delay_between_actions > 0:
                        self._schedule_delayed_open()
                    else:
                        self._open_pos_session()
                
            self.write({
                'last_run_date': fields.Datetime.now(),
                'last_run_status': 'success',
                'last_error_message': False,
                'total_executions': self.total_executions + 1,
                'success_count': self.success_count + 1,
            })
            
            if self.notify_on_success:
                self._send_notification(
                    _('Thành công'),
                    _('Thực thi thành công lúc %s') % fields.Datetime.now()
                )
            
            self.message_post(
                body=_('Thực thi thành công lúc %s') % fields.Datetime.now()
            )
            
        except Exception as e:
            error_msg = str(e)
            _logger.error(f'Lỗi khi thực thi settle action: {error_msg}', exc_info=True)
            
            self.write({
                'last_run_date': fields.Datetime.now(),
                'last_run_status': 'failed',
                'last_error_message': error_msg,
                'total_executions': self.total_executions + 1,
                'failed_count': self.failed_count + 1,
            })
            
            if self.notify_on_error:
                self._send_notification(
                    _('Lỗi'),
                    _('Thực thi thất bại: %s') % error_msg,
                    notification_type='danger'
                )
            
            self.message_post(
                body=_('Thực thi thất bại: %s') % error_msg,
                message_type='notification',
                subtype_xmlid='mail.mt_note',
            )
            
            raise

    def _close_pos_session(self):
        """Đóng phiên POS"""
        self.ensure_one()
        
        open_sessions = self.env['pos.session'].search([
            ('config_id', '=', self.pos_config_id.id),
            ('state', '=', 'opened'),
        ])
        
        if not open_sessions:
            msg = f'Không tìm thấy phiên mở cho POS: {self.pos_config_id.name}'
            _logger.warning(msg)
            if not self.skip_if_no_session:
                raise UserError(_(msg))
            return {'state': 'not_open_session'}
        
        for session in open_sessions:
            try:
                if self.check_orders_before_close:
                    draft_orders = self.env['pos.order'].search([
                        ('session_id', '=', session.id),
                        ('state', 'in', ['draft', 'paid']),
                    ])
                    if draft_orders:
                        _logger.warning(
                            f'Phiên {session.name} có {len(draft_orders)} đơn hàng chưa hoàn thành'
                        )
                        if not self.auto_validate_session:
                            raise UserError(
                                _('Phiên %s có %d đơn hàng chưa hoàn thành. '
                                'Vui lòng hoàn thành các đơn hàng trước khi đóng phiên.') 
                                % (session.name, len(draft_orders))
                            )
                
                session.update_closing_control_state_session(notes='Auto close by scheduled task')
                
                if session.config_id.cash_control:
                    cash_payment_method = session.payment_method_ids.filtered(
                        lambda pm: pm.is_cash_count
                    )
                    if cash_payment_method:
                        expected_amount = sum(
                            session.statement_ids.filtered(
                                lambda s: s.journal_id.id == cash_payment_method.journal_id.id
                            ).mapped('balance_end_real')
                        )
                        
                        session.post_closing_cash_details(counted_cash=expected_amount)
                
                bank_payment_method_diff_pairs = []
                for pm in session.payment_method_ids.filtered(lambda p: p.type == 'bank'):
                    bank_payment_method_diff_pairs.append([pm.id, 0.0])
                
                result = session.close_session_from_ui(
                    bank_payment_method_diff_pairs
                )
                
                if not result.get('successful', True):
                    raise UserError(
                        _('Không thể đóng phiên: %s') % result.get('message', 'Unknown error')
                    )
                
                if self.auto_validate_session:
                    if session.state == 'closing_control':
                        session.action_pos_session_validate()
                
                _logger.info(f'Đã đóng phiên POS: {session.name}')
                
            except Exception as e:
                error_msg = str(e)
                _logger.error(f'Lỗi khi đóng phiên {session.name}: {error_msg}', exc_info=True)
                raise UserError(
                    _('Lỗi khi đóng phiên %s: %s') % (session.name, error_msg)
                )

    def _open_pos_session(self):
        """Mở phiên POS mới"""
        self.ensure_one()
        
        existing_session = self.env['pos.session'].search([
            ('config_id', '=', self.pos_config_id.id),
            ('state', 'in', ['opened', 'opening_control']),
        ], limit=1)
        
        if existing_session:
            msg = f'Đã có phiên đang mở: {existing_session.name}'
            _logger.warning(msg)
            if not self.skip_if_session_exists:
                raise UserError(_(msg))
            if existing_session.state == 'opening_control':
                existing_session.set_opening_control(0, 'Open session cron job')
                _logger.info(f'Đã mở phiên POS mới: {existing_session.name}')
            return existing_session
        
        session = self.env['pos.session'].create({
            'config_id': self.pos_config_id.id,
            'user_id': self.user_id.id,
        })
        
        session.action_pos_session_open()
        session.set_opening_control(0,'Open session cron job')
        _logger.info(f'Đã mở phiên POS mới: {session.name}')
        return session

    def _schedule_delayed_open(self):
        """Lên lịch mở phiên sau một khoảng delay"""
        self.ensure_one()
        
        next_run = fields.Datetime.now() + timedelta(minutes=self.delay_between_actions)
        
        # Tìm delayed cron đã tồn tại cho config này
        delayed_cron = self.env['ir.cron'].sudo().search([
            ('name', '=', f'Delayed Open Session: {self.name}'),
            ('model_id', '=', self.env.ref('pos_customer_debt.model_settle_configuration').id),
        ], limit=1)
        
        if delayed_cron:
            _logger.info(f'Đã cập nhật delayed cron (ID: {delayed_cron.id}) - chạy lúc: {next_run}')
        else:
            # Tạo mới nếu chưa có
            delayed_cron = self.env['ir.cron'].sudo().create({
                'name': f'Delayed Open Session: {self.name}',
                'model_id': self.env.ref('pos_customer_debt.model_settle_configuration').id,
                'state': 'code',
                'code': f'model.browse({self.id})._open_pos_session()',
                'interval_number': self.delay_between_actions,
                'interval_type': 'minutes',
                'active': True,
                'nextcall': next_run,
                'user_id': self.user_id.id,
            })
            _logger.info(f'Đã tạo delayed cron mới (ID: {delayed_cron.id}) - chạy lúc: {next_run}')
    
    def _send_notification(self, title, message, notification_type='success'):
        """Gửi thông báo cho users"""
        self.ensure_one()
        
        users_to_notify = self.notify_user_ids
        if not users_to_notify:
            users_to_notify = self.user_id
        
        for user in users_to_notify:
            self.env['bus.bus']._sendone(
                user.partner_id,
                'simple_notification',
                {
                    'title': title,
                    'message': message,
                    'type': notification_type,
                    'sticky': notification_type == 'danger',
                }
            )

    def _calculate_next_call(self) -> datetime:
        """Calculate the next scheduled backup time."""
        self.ensure_one()
        now = fields.Datetime.context_timestamp(self, datetime.now())

        if self.backup_frequency == "hourly":
            total_minutes = (self.backup_hour * 60) + self.backup_minute
            if total_minutes <= 0:
                total_minutes = 60
            next_dt = now + timedelta(minutes=total_minutes)

        elif self.backup_frequency == "daily":
            next_dt = now.replace(
                hour=self.backup_hour,
                minute=self.backup_minute,
                second=0,
                microsecond=0,
            )
            if next_dt <= now:
                next_dt += timedelta(days=1)

        elif self.backup_frequency == "weekly":
            target_weekday = int(self.backup_weekday)
            days_ahead = (target_weekday - now.weekday() + 7) % 7

            if days_ahead == 0:
                target_time = now.replace(
                    hour=self.backup_hour,
                    minute=self.backup_minute,
                    second=0,
                    microsecond=0,
                )
                if target_time <= now:
                    days_ahead = 7

            next_dt = (now + timedelta(days=days_ahead)).replace(
                hour=self.backup_hour,
                minute=self.backup_minute,
                second=0,
                microsecond=0,
            )

        elif self.backup_frequency == "monthly":
            next_dt = self._calculate_monthly_next_call(now)

        else:
            next_dt = now.replace(
                hour=self.backup_hour,
                minute=self.backup_minute,
                second=0,
                microsecond=0,
            )
            if next_dt <= now:
                next_dt += timedelta(days=1)

        next_dt_utc = next_dt.astimezone(pytz.UTC).replace(tzinfo=None)
        return next_dt_utc

    def _calculate_monthly_next_call(self, now: datetime) -> datetime:
        """
        Calculate next monthly backup date.
        Handles edge cases like day 31 in months with fewer days.
        """
        target_day = self.backup_day_of_month
        year = now.year
        month = now.month

        _, last_day = calendar.monthrange(year, month)

        actual_day = min(target_day, last_day)

        try:
            next_dt = now.replace(
                day=actual_day,
                hour=self.backup_hour,
                minute=self.backup_minute,
                second=0,
                microsecond=0,
            )
        except ValueError:
            next_dt = now.replace(
                day=last_day,
                hour=self.backup_hour,
                minute=self.backup_minute,
                second=0,
                microsecond=0,
            )

        if next_dt <= now:
            if month == 12:
                year += 1
                month = 1
            else:
                month += 1

            _, last_day = calendar.monthrange(year, month)
            actual_day = min(target_day, last_day)

            next_dt = next_dt.replace(
                year=year,
                month=month,
                day=actual_day,
            )

        return next_dt

    def _get_interval_number(self) -> int:
        """Return the interval number for cron scheduling."""
        if self.backup_frequency == "hourly":
            total_minutes = (self.backup_hour * 60) + self.backup_minute
            return total_minutes if total_minutes > 0 else 60
        elif self.backup_frequency == "daily":
            return 1
        elif self.backup_frequency == "weekly":
            return 7
        elif self.backup_frequency == "monthly":
            return 30
        return 1

    def _get_interval_type(self) -> str:
        """Return the interval type for cron scheduling."""
        if self.backup_frequency == "hourly":
            return "minutes"
        else:
            return "days"


# -*- coding: utf-8 -*-
from datetime import datetime, time
from odoo import models, fields, api
from odoo.exceptions import ValidationError


class ParttimeShift(models.Model):
    _name = 'hr.parttime.shift'
    _description = 'Lịch phân ca làm việc part-time'
    _order = 'shift_date desc, start_time asc'

    name = fields.Char(
        string='Tên ca làm',
        compute='_compute_name',
        store=True
    )
    employee_id = fields.Many2one(
        'hr.employee',
        string='Nhân viên',
        required=True
    )
    shift_date = fields.Date(
        string='Ngày làm việc',
        required=True,
        default=fields.Date.context_today
    )
    shift_type = fields.Selection(
        [
            ('morning', 'Ca Sáng (07:00 - 12:00)'),
            ('afternoon', 'Ca Chiều (12:00 - 17:00)'),
            ('evening', 'Ca Tối (17:00 - 22:30)'),
        ],
        string='Khung ca',
        required=True,
        default='morning'
    )
    start_time = fields.Float(
        string='Giờ bắt đầu',
        default=7.0,
        help='Định dạng số thập phân (VD: 7.5 = 07:30)'
    )
    end_time = fields.Float(
        string='Giờ kết thúc',
        default=12.0,
        help='Định dạng số thập phân (VD: 22.5 = 22:30)'
    )
    duration_hours = fields.Float(
        string='Số giờ làm',
        compute='_compute_duration',
        store=True
    )
    start_datetime = fields.Datetime(
        string='Bắt đầu (Calendar)',
        compute='_compute_datetimes',
        store=True
    )
    stop_datetime = fields.Datetime(
        string='Kết thúc (Calendar)',
        compute='_compute_datetimes',
        store=True
    )
    shift_coefficient = fields.Float(
        string='Hệ số ca',
        default=1.0,
        help='VD: 1.0 cho ca thường, 1.2 cho ca tối/cuối tuần'
    )
    note = fields.Text(string='Ghi chú')
    state = fields.Selection(
        [
            ('draft', 'Nháp'),
            ('confirmed', 'Đã duyệt'),
            ('done', 'Hoàn thành'),
            ('cancelled', 'Đã hủy'),
        ],
        string='Trạng thái',
        default='draft',
        required=True
    )

    @api.onchange('shift_type')
    def _onchange_shift_type(self):
        if self.shift_type == 'morning':
            self.start_time = 7.0
            self.end_time = 12.0
            self.shift_coefficient = 1.0
        elif self.shift_type == 'afternoon':
            self.start_time = 12.0
            self.end_time = 17.0
            self.shift_coefficient = 1.0
        elif self.shift_type == 'evening':
            self.start_time = 17.0
            self.end_time = 22.5
            self.shift_coefficient = 1.2

    @api.depends('employee_id', 'shift_date', 'shift_type')
    def _compute_name(self):
        type_labels = dict(self._fields['shift_type'].selection)
        for rec in self:
            emp = rec.employee_id.name or 'NV'
            label = type_labels.get(rec.shift_type, '')
            rec.name = f"{emp} - {label}"

    @api.depends('start_time', 'end_time')
    def _compute_duration(self):
        for rec in self:
            rec.duration_hours = max(0.0, rec.end_time - rec.start_time)

    @api.depends('shift_date', 'start_time', 'end_time')
    def _compute_datetimes(self):
        for rec in self:
            if rec.shift_date:
                s_h = int(rec.start_time)
                s_m = int(round((rec.start_time - s_h) * 60))
                e_h = int(rec.end_time)
                e_m = int(round((rec.end_time - e_h) * 60))
                rec.start_datetime = datetime.combine(rec.shift_date, time(s_h, s_m))
                rec.stop_datetime = datetime.combine(rec.shift_date, time(e_h, e_m))
            else:
                rec.start_datetime = False
                rec.stop_datetime = False

    @api.constrains('start_time', 'end_time')
    def _check_valid_time(self):
        for rec in self:
            if rec.start_time < 0 or rec.end_time > 24:
                raise ValidationError('Giờ làm việc phải nằm trong khoảng từ 00:00 đến 24:00!')
            if rec.end_time <= rec.start_time:
                raise ValidationError('Giờ kết thúc phải lớn hơn giờ bắt đầu!')

    @api.constrains('employee_id', 'shift_date', 'shift_type', 'state')
    def _check_duplicate_shift(self):
        for rec in self:
            if rec.state == 'cancelled':
                continue
            domain = [
                ('id', '!=', rec.id),
                ('employee_id', '=', rec.employee_id.id),
                ('shift_date', '=', rec.shift_date),
                ('shift_type', '=', rec.shift_type),
                ('state', '!=', 'cancelled'),
            ]
            if self.search_count(domain) > 0:
                raise ValidationError(
                    f"Nhân viên {rec.employee_id.name} đã được xếp trùng ca trong ngày {rec.shift_date}!"
                )

    def action_confirm(self):
        for rec in self:
            rec.state = 'confirmed'

    def action_done(self):
        for rec in self:
            rec.state = 'done'

    def action_cancel(self):
        for rec in self:
            rec.state = 'cancelled'

    def action_reset_draft(self):
        for rec in self:
            rec.state = 'draft'
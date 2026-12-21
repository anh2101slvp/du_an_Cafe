# -*- coding: utf-8 -*-
from odoo import models, fields, api
from odoo.exceptions import ValidationError


class ParttimePayslip(models.Model):
    _name = 'hr.parttime.payslip'
    _description = 'Phiếu tính lương ca làm việc part-time'
    _order = 'date_end desc, id desc'

    name = fields.Char(
        string='Mã / Tên phiếu lương',
        compute='_compute_name',
        store=True
    )
    employee_id = fields.Many2one(
        'hr.employee',
        string='Nhân viên',
        required=True
    )
    date_start = fields.Date(
        string='Từ ngày',
        required=True,
        default=fields.Date.context_today
    )
    date_end = fields.Date(
        string='Đến ngày',
        required=True,
        default=fields.Date.context_today
    )
    total_hours = fields.Float(
        string='Tổng số giờ làm',
        required=True,
        default=0.0
    )
    hourly_rate = fields.Float(
        string='Đơn giá giờ (VNĐ)',
        required=True,
        default=25000.0
    )
    shift_coefficient = fields.Float(
        string='Hệ số ca',
        required=True,
        default=1.0,
        help='VD: 1.0 cho ca thường, 1.2 cho ca tối/cuối tuần, 2.0 cho ngày lễ'
    )
    base_salary = fields.Float(
        string='Lương theo giờ (VNĐ)',
        compute='_compute_salary',
        store=True
    )
    bonus = fields.Float(
        string='Thưởng / Phụ cấp (VNĐ)',
        default=0.0
    )
    deduction = fields.Float(
        string='Phạt / Khấu trừ (VNĐ)',
        default=0.0
    )
    net_salary = fields.Float(
        string='Thực lĩnh (VNĐ)',
        compute='_compute_salary',
        store=True
    )
    note = fields.Text(string='Ghi chú')
    state = fields.Selection(
        [
            ('draft', 'Nháp'),
            ('confirmed', 'Đã chốt'),
            ('paid', 'Đã thanh toán'),
        ],
        string='Trạng thái',
        default='draft',
        required=True
    )

    @api.depends('employee_id', 'date_start', 'date_end')
    def _compute_name(self):
        for rec in self:
            emp = rec.employee_id.name or 'NV'
            d_start = str(rec.date_start) if rec.date_start else ''
            d_end = str(rec.date_end) if rec.date_end else ''
            rec.name = f"Phiếu lương {emp} ({d_start} - {d_end})"

    @api.depends('total_hours', 'hourly_rate', 'shift_coefficient', 'bonus', 'deduction')
    def _compute_salary(self):
        for rec in self:
            base = rec.total_hours * rec.hourly_rate * rec.shift_coefficient
            rec.base_salary = base
            rec.net_salary = max(0.0, base + rec.bonus - rec.deduction)

    @api.constrains('date_start', 'date_end')
    def _check_dates(self):
        for rec in self:
            if rec.date_start and rec.date_end and rec.date_end < rec.date_start:
                raise ValidationError('Ngày kết thúc kỳ lương không được nhỏ hơn ngày bắt đầu!')

    @api.constrains('total_hours', 'hourly_rate', 'shift_coefficient', 'bonus', 'deduction')
    def _check_amounts(self):
        for rec in self:
            if rec.total_hours < 0 or rec.hourly_rate < 0 or rec.bonus < 0 or rec.deduction < 0:
                raise ValidationError('Số giờ, đơn giá, tiền thưởng và tiền phạt không được là số âm!')
            if rec.shift_coefficient <= 0:
                raise ValidationError('Hệ số ca phải lớn hơn 0!')

    def action_confirm(self):
        for rec in self:
            rec.state = 'confirmed'

    def action_paid(self):
        for rec in self:
            rec.state = 'paid'

    def action_reset_draft(self):
        for rec in self:
            rec.state = 'draft'
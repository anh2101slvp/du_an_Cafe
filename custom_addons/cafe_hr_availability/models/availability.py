# -*- coding: utf-8 -*-
from odoo import models, fields, api
from odoo.exceptions import ValidationError


class ParttimeAvailability(models.Model):
    _name = 'hr.parttime.availability'
    _description = 'Phiếu đăng ký lịch rảnh nhân viên part-time'
    _order = 'register_date desc, id desc'

    name = fields.Char(
        string='Mã phiếu',
        compute='_compute_name',
        store=True
    )
    employee_id = fields.Many2one(
        'hr.employee',
        string='Nhân viên',
        required=True,
        default=lambda self: self.env.user.employee_id
    )
    register_date = fields.Date(
        string='Ngày đăng ký rảnh',
        required=True,
        default=fields.Date.context_today
    )
    shift_slot = fields.Selection(
        [
            ('morning', 'Ca Sáng (07:00 - 12:00)'),
            ('afternoon', 'Ca Chiều (12:00 - 17:00)'),
            ('evening', 'Ca Tối (17:00 - 22:30)'),
            ('full', 'Cả ngày (Sáng - Chiều - Tối)'),
        ],
        string='Khung giờ rảnh',
        required=True,
        default='morning'
    )
    note = fields.Text(string='Ghi chú (VD: lịch học, bận đột xuất...)')
    state = fields.Selection(
        [
            ('draft', 'Nháp'),
            ('submitted', 'Chờ duyệt'),
            ('approved', 'Đã duyệt'),
            ('rejected', 'Từ chối'),
        ],
        string='Trạng thái',
        default='draft',
        required=True
    )

    @api.depends('employee_id', 'register_date', 'shift_slot')
    def _compute_name(self):
        slot_labels = dict(self._fields['shift_slot'].selection)
        for rec in self:
            emp = rec.employee_id.name or 'NV'
            date_str = str(rec.register_date) if rec.register_date else ''
            slot = slot_labels.get(rec.shift_slot, '')
            rec.name = f"{emp} - {date_str} ({slot})"

    @api.constrains('employee_id', 'register_date', 'shift_slot')
    def _check_duplicate_availability(self):
        for rec in self:
            if rec.state == 'rejected':
                continue
            domain = [
                ('id', '!=', rec.id),
                ('employee_id', '=', rec.employee_id.id),
                ('register_date', '=', rec.register_date),
                ('shift_slot', '=', rec.shift_slot),
                ('state', '!=', 'rejected'),
            ]
            if self.search_count(domain) > 0:
                raise ValidationError(
                    'Nhân viên này đã đăng ký khung giờ rảnh này trong cùng ngày rồi!'
                )

    def action_submit(self):
        for rec in self:
            rec.state = 'submitted'

    def action_approve(self):
        for rec in self:
            rec.state = 'approved'

    def action_reject(self):
        for rec in self:
            rec.state = 'rejected'

    def action_reset_draft(self):
        for rec in self:
            rec.state = 'draft'
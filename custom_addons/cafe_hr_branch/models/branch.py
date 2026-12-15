# -*- coding: utf-8 -*-
from odoo import api, fields, models  # type: ignore[import-not-found]


class CafeBranch(models.Model):
    _name = 'hr.cafe.branch'
    _description = 'Chi nhánh Quán Cà phê / Trà sữa'
    _order = 'code asc, name asc'

    code = fields.Char(string='Mã chi nhánh', required=True, copy=False)
    name = fields.Char(string='Tên chi nhánh', required=True)
    address = fields.Char(string='Địa chỉ quán', required=True)
    phone = fields.Char(string='Số điện thoại quán')
    manager_id = fields.Many2one('hr.employee', string='Quản lý cơ sở')
    active = fields.Boolean(string='Đang hoạt động', default=True)

    employee_ids = fields.One2many(
        'hr.employee', 'cafe_branch_id', string='Danh sách nhân viên'
    )
    employee_count = fields.Integer(
        string='Số lượng nhân viên',
        compute='_compute_employee_count',
        store=True
    )

    _sql_constraints = [
        ('code_unique', 'unique(code)', 'Mã chi nhánh đã tồn tại, vui lòng nhập mã khác!')
    ]

    @api.depends('employee_ids')
    def _compute_employee_count(self):
        for branch in self:
            branch.employee_count = len(branch.employee_ids)


class HrEmployeeInherit(models.Model):
    _inherit = 'hr.employee'

    cafe_branch_id = fields.Many2one(
        'hr.cafe.branch',
        string='Chi nhánh làm việc',
        tracking=True
    )
    cafe_position = fields.Selection(
        [
            ('barista', 'Pha chế (Barista)'),
            ('cashier', 'Thu ngân (Cashier)'),
            ('waiter', 'Phục vụ (Waiter)'),
            ('manager', 'Quản lý ca'),
        ],
        string='Vị trí tại quán',
        default='waiter'
    )
    hourly_wage = fields.Float(
        string='Mức lương theo giờ (VNĐ)',
        default=25000.0,
        help='Đơn giá lương cơ bản tính theo mỗi giờ làm việc'
    )

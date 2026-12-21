# -*- coding: utf-8 -*-
from odoo import models, fields, api
from odoo.exceptions import UserError


class ParttimePayslipBridge(models.Model):
    _inherit = 'hr.parttime.payslip'

    shift_count = fields.Integer(
        string='Số ca đã hoàn thành',
        readonly=True,
        default=0
    )

    @api.onchange('employee_id')
    def _onchange_employee_fetch_rate(self):
        if self.employee_id and self.employee_id.hourly_wage > 0:
            self.hourly_rate = self.employee_id.hourly_wage

    def action_fetch_shifts(self):
        Shift = self.env['hr.parttime.shift']
        for rec in self:
            if not rec.employee_id or not rec.date_start or not rec.date_end:
                raise UserError('Vui lòng chọn đầy đủ Nhân viên, Từ ngày và Đến ngày trước khi lấy dữ liệu ca!')

            shifts = Shift.search([
                ('employee_id', '=', rec.employee_id.id),
                ('shift_date', '>=', rec.date_start),
                ('shift_date', '<=', rec.date_end),
                ('state', '=', 'done'),
            ])

            if not shifts:
                raise UserError(
                    f"Không tìm thấy ca làm việc nào ở trạng thái 'Hoàn thành' của {rec.employee_id.name} "
                    f"từ ngày {rec.date_start} đến {rec.date_end}!"
                )

            total_hours = sum(s.duration_hours for s in shifts)
            weighted_hours = sum(s.duration_hours * s.shift_coefficient for s in shifts)
            avg_coeff = round(weighted_hours / total_hours, 4) if total_hours > 0 else 1.0

            vals = {
                'total_hours': total_hours,
                'shift_coefficient': avg_coeff,
                'shift_count': len(shifts),
            }
            if rec.employee_id.hourly_wage > 0:
                vals['hourly_rate'] = rec.employee_id.hourly_wage

            rec.write(vals)
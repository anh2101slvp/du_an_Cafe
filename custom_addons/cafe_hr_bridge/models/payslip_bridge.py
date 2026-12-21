import calendar
from datetime import date
from odoo import api, fields, models, _
from odoo.exceptions import UserError


class HrParttimePayslipBridge(models.Model):
    _inherit = 'hr.parttime.payslip'

    shift_count = fields.Integer(
        string='Số ca hoàn thành',
        compute='_compute_shift_count',
        store=False,
    )

    @api.model
    def default_get(self, fields_list):
        """Mở form tạo mới có sẵn kỳ lương từ đầu tháng đến cuối tháng hiện tại."""
        res = super().default_get(fields_list)
        today = date.today()
        first_day = today.replace(day=1)
        last_day = today.replace(day=calendar.monthrange(today.year, today.month)[1])
        if 'date_start' in fields_list and not res.get('date_start'):
            res['date_start'] = first_day
        if 'date_end' in fields_list and not res.get('date_end'):
            res['date_end'] = last_day
        return res

    def _compute_vals_from_shifts(self, employee, date_start, date_end):
        """Tính đơn giá giờ, tổng giờ, hệ số ca gia quyền và số ca đã hoàn thành."""
        vals = {
            'hourly_rate': employee.hourly_wage if employee else 0.0,
            'total_hours': 0.0,
            'shift_coefficient': 1.0,
            'shift_count': 0,
        }
        emp_id = employee._origin.id if employee else False
        if not (emp_id and date_start and date_end):
            return vals

        shifts = self.env['hr.parttime.shift'].search([
            ('employee_id', '=', emp_id),
            ('shift_date', '>=', date_start),
            ('shift_date', '<=', date_end),
            ('state', '=', 'done'),
        ])
        total_hours = sum(shifts.mapped('duration_hours'))
        weighted = sum(s.duration_hours * s.shift_coefficient for s in shifts)
        vals['shift_count'] = len(shifts)
        vals['total_hours'] = total_hours
        vals['shift_coefficient'] = (weighted / total_hours) if total_hours else 1.0
        return vals

    @api.depends('employee_id', 'date_start', 'date_end')
    def _compute_shift_count(self):
        for rec in self:
            vals = rec._compute_vals_from_shifts(rec.employee_id, rec.date_start, rec.date_end)
            rec.shift_count = vals['shift_count']

    @api.onchange('employee_id', 'date_start', 'date_end')
    def _onchange_auto_fetch_shifts(self):
        """Tự động điền ngay trên form khi tạo mới (trước khi bấm Lưu)."""
        for rec in self:
            vals = rec._compute_vals_from_shifts(rec.employee_id, rec.date_start, rec.date_end)
            rec.hourly_rate = vals['hourly_rate']
            rec.total_hours = vals['total_hours']
            rec.shift_coefficient = vals['shift_coefficient']
            rec.shift_count = vals['shift_count']

    @api.model_create_multi
    def create(self, vals_list):
        """Tự động đồng bộ dữ liệu ca khi lưu (cả từ backend lẫn Web App /cafe-hr)."""
        for vals in vals_list:
            emp = self.env['hr.employee'].browse(vals['employee_id']) if vals.get('employee_id') else None
            auto_vals = self._compute_vals_from_shifts(emp, vals.get('date_start'), vals.get('date_end'))
            auto_vals.pop('shift_count', None)
            vals.update(auto_vals)
        return super().create(vals_list)

    def write(self, vals):
        res = super().write(vals)
        if (
            any(k in vals for k in ('employee_id', 'date_start', 'date_end'))
            and not self.env.context.get('skip_auto_shift_sync')
        ):
            for rec in self.filtered(lambda r: r.state == 'draft'):
                auto_vals = rec._compute_vals_from_shifts(rec.employee_id, rec.date_start, rec.date_end)
                auto_vals.pop('shift_count', None)
                rec.with_context(skip_auto_shift_sync=True).write(auto_vals)
        return res

    def action_fetch_shifts(self):
        """Nút cập nhật lại nếu có ca mới vừa chuyển sang Hoàn thành."""
        for rec in self:
            if not rec.employee_id or not rec.date_start or not rec.date_end:
                raise UserError(_('Vui lòng chọn Nhân viên, Từ ngày và Đến ngày trước khi cập nhật.'))
            auto_vals = rec._compute_vals_from_shifts(rec.employee_id, rec.date_start, rec.date_end)
            auto_vals.pop('shift_count', None)
            rec.with_context(skip_auto_shift_sync=True).write(auto_vals)
        return True
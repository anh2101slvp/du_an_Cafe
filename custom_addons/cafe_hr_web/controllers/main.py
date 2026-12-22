# -*- coding: utf-8 -*-
import json
from urllib.parse import quote
from odoo import http, fields
from odoo.http import request
from odoo.exceptions import ValidationError, UserError


class CafeHrWebApp(http.Controller):

    def _redirect_with_msg(self, path, msg=None, err=None):
        params = []
        if msg:
            params.append(f"msg={quote(str(msg))}")
        if err:
            params.append(f"err={quote(str(err))}")
        url = path + ('?' + '&'.join(params) if params else '')
        return request.redirect(url)

    def _base_values(self, active_tab, kwargs):
        env = request.env
        return {
            'active_tab': active_tab,
            'user_name': env.user.name,
            'today': fields.Date.context_today(env.user),
            'msg': kwargs.get('msg'),
            'err': kwargs.get('err'),
            'is_manager': env.user.has_group('hr.group_hr_user'),
            'has_bridge': hasattr(env['hr.parttime.payslip'], 'action_fetch_shifts'),
        }

    def _get_current_employee(self):
        return request.env['hr.employee'].sudo().search(
            [('user_id', '=', request.env.user.id)], limit=1
        )

    def _only_manager(self):
        """Nếu không phải Admin/Quản lý thì đẩy thẳng về trang Đăng ký lịch rảnh."""
        if not request.env.user.has_group('hr.group_hr_user'):
            return request.redirect('/cafe-hr/availability')
        return None

    # ==================== 1. TRANG TỔNG QUAN ====================
    @http.route('/cafe-hr', type='http', auth='user', website=False)
    def dashboard(self, **kwargs):
        redir = self._only_manager()
        if redir:
            return redir

        env = request.env
        today = fields.Date.context_today(env.user)
        vals = self._base_values('dashboard', kwargs)

        Branch = env['hr.cafe.branch'].sudo()
        Emp = env['hr.employee'].sudo()
        Avail = env['hr.parttime.availability'].sudo()
        Shift = env['hr.parttime.shift'].sudo()
        Payslip = env['hr.parttime.payslip'].sudo()

        pending_avails = Avail.search(
            [('state', '=', 'submitted')], order='register_date asc', limit=8
        )
        today_shifts = Shift.search(
            [('shift_date', '=', today), ('state', '!=', 'cancelled')],
            order='start_time asc'
        )
        total_net_salary = sum(Payslip.search([]).mapped('net_salary'))
        pending_avail_count = Avail.search_count([('state', '=', 'submitted')])

        vals.update({
            'branch_count': Branch.search_count([('active', '=', True)]),
            'employee_count': Emp.search_count([('active', '=', True)]),
            'pending_avail_count': pending_avail_count,
            'today_shift_count': len(today_shifts),
            'total_net_salary': total_net_salary,
            'today_shifts': today_shifts,
            'pending_avails': pending_avails,
            'shift_type_labels': dict(env['hr.parttime.shift']._fields['shift_type'].selection),
            'shift_state_labels': dict(env['hr.parttime.shift']._fields['state'].selection),
            'slot_labels': dict(env['hr.parttime.availability']._fields['shift_slot'].selection),
        })
        return request.render('cafe_hr_web.page_dashboard', vals)

    # ==================== 2. CHI NHÁNH & NHÂN VIÊN (TV1) ====================
    @http.route('/cafe-hr/branches', type='http', auth='user', website=False)
    def branches_page(self, **kwargs):
        redir = self._only_manager()
        if redir:
            return redir

        env = request.env
        vals = self._base_values('branches', kwargs)
        vals.update({
            'branches': env['hr.cafe.branch'].sudo().search([], order='code asc'),
            'employees': env['hr.employee'].sudo().search([('active', '=', True)], order='name asc'),
            'pos_labels': dict(env['hr.employee']._fields['cafe_position'].selection),
        })
        return request.render('cafe_hr_web.page_branches', vals)

    @http.route('/cafe-hr/branches/create', type='http', auth='user', methods=['POST'], website=False)
    def branch_create(self, **post):
        if not request.env.user.has_group('hr.group_hr_user'):
            return self._redirect_with_msg('/cafe-hr/availability', err='Chỉ quản lý/admin mới có quyền tạo chi nhánh!')
        try:
            request.env['hr.cafe.branch'].create({
                'code': (post.get('code') or '').strip(),
                'name': (post.get('name') or '').strip(),
                'address': (post.get('address') or '').strip(),
                'phone': (post.get('phone') or '').strip(),
                'manager_id': int(post['manager_id']) if post.get('manager_id') else False,
            })
            return self._redirect_with_msg('/cafe-hr/branches', msg='Đã tạo chi nhánh mới thành công!')
        except Exception as e:
            return self._redirect_with_msg('/cafe-hr/branches', err=f'Không thể tạo chi nhánh: {e}')

    @http.route('/cafe-hr/branches/delete/<int:rec_id>', type='http', auth='user', methods=['POST'], website=False)
    def branch_delete(self, rec_id, **post):
        if not request.env.user.has_group('hr.group_hr_user'):
            return self._redirect_with_msg('/cafe-hr/availability', err='Chỉ quản lý/admin mới có quyền xóa chi nhánh!')
        try:
            request.env['hr.cafe.branch'].browse(rec_id).unlink()
            return self._redirect_with_msg('/cafe-hr/branches', msg='Đã xóa chi nhánh!')
        except Exception as e:
            return self._redirect_with_msg('/cafe-hr/branches', err=f'Không thể xóa: {e}')

    @http.route('/cafe-hr/employees/update/<int:emp_id>', type='http', auth='user', methods=['POST'], website=False)
    def employee_update(self, emp_id, **post):
        if not request.env.user.has_group('hr.group_hr_user'):
            return self._redirect_with_msg('/cafe-hr/availability', err='Chỉ quản lý/admin mới có quyền cập nhật hồ sơ nhân viên!')
        try:
            emp = request.env['hr.employee'].browse(emp_id)
            emp.write({
                'cafe_branch_id': int(post['cafe_branch_id']) if post.get('cafe_branch_id') else False,
                'cafe_position': post.get('cafe_position') or 'waiter',
                'hourly_wage': float(post.get('hourly_wage') or 0),
            })
            return self._redirect_with_msg('/cafe-hr/branches', msg=f'Đã cập nhật hồ sơ {emp.name}!')
        except Exception as e:
            return self._redirect_with_msg('/cafe-hr/branches', err=f'Lỗi cập nhật nhân viên: {e}')

    # ==================== 3. ĐĂNG KÝ LỊCH RẢNH (TV2) ====================
    @http.route('/cafe-hr/availability', type='http', auth='user', website=False)
    def availability_page(self, **kwargs):
        env = request.env
        vals = self._base_values('availability', kwargs)
        is_manager = vals['is_manager']

        Avail = env['hr.parttime.availability'].sudo()
        Emp = env['hr.employee'].sudo()

        if is_manager:
            records = Avail.search([], order='register_date desc, id desc')
            employees = Emp.search([('active', '=', True)], order='name asc')
        else:
            my_emp = self._get_current_employee()
            records = Avail.search(
                [('employee_id', '=', my_emp.id)] if my_emp else [('id', '=', 0)],
                order='register_date desc, id desc'
            )
            employees = my_emp

        vals.update({
            'records': records,
            'employees': employees,
            'slot_labels': dict(env['hr.parttime.availability']._fields['shift_slot'].selection),
            'state_labels': dict(env['hr.parttime.availability']._fields['state'].selection),
        })
        return request.render('cafe_hr_web.page_availability', vals)

    @http.route('/cafe-hr/availability/create', type='http', auth='user', methods=['POST'], website=False)
    def availability_create(self, **post):
        env = request.env
        is_manager = env.user.has_group('hr.group_hr_user')
        try:
            if is_manager:
                emp_id = int(post['employee_id'])
            else:
                my_emp = self._get_current_employee()
                if not my_emp:
                    return self._redirect_with_msg(
                        '/cafe-hr/availability',
                        err='Tài khoản của bạn chưa được liên kết với hồ sơ Nhân viên!'
                    )
                emp_id = my_emp.id

            rec = env['hr.parttime.availability'].sudo().create({
                'employee_id': emp_id,
                'register_date': post['register_date'],
                'shift_slot': post['shift_slot'],
                'note': post.get('note') or '',
            })
            # Tự động gửi duyệt ngay để Admin chỉ cần bấm Duyệt
            if rec.state == 'draft':
                rec.sudo().action_submit()

            return self._redirect_with_msg('/cafe-hr/availability', msg='Đã gửi đăng ký lịch rảnh chờ duyệt!')
        except (ValidationError, UserError) as e:
            return self._redirect_with_msg('/cafe-hr/availability', err=e.args[0])
        except Exception as e:
            return self._redirect_with_msg('/cafe-hr/availability', err=str(e))

    @http.route('/cafe-hr/availability/action/<int:rec_id>/<string:act>', type='http', auth='user', methods=['POST'], website=False)
    def availability_action(self, rec_id, act, **post):
        env = request.env
        is_manager = env.user.has_group('hr.group_hr_user')
        rec = env['hr.parttime.availability'].sudo().browse(rec_id)
        try:
            if act in ('approve', 'reject', 'draft') and not is_manager:
                return self._redirect_with_msg('/cafe-hr/availability', err='Chỉ quản lý/admin mới có quyền duyệt lịch rảnh!')

            if act == 'delete' and not is_manager:
                my_emp = self._get_current_employee()
                if not my_emp or rec.employee_id.id != my_emp.id or rec.state == 'approved':
                    return self._redirect_with_msg('/cafe-hr/availability', err='Bạn chỉ có thể xóa lịch rảnh của mình khi chưa được duyệt!')

            if act == 'submit':
                rec.action_submit()
            elif act == 'approve':
                rec.action_approve()
            elif act == 'reject':
                rec.action_reject()
            elif act == 'draft':
                rec.action_reset_draft()
            elif act == 'delete':
                rec.unlink()
            return self._redirect_with_msg('/cafe-hr/availability', msg='Đã cập nhật trạng thái lịch rảnh!')
        except Exception as e:
            return self._redirect_with_msg('/cafe-hr/availability', err=str(e))

    # ==================== 4. XẾP CA LÀM VIỆC (TV3) ====================
    @http.route('/cafe-hr/shifts', type='http', auth='user', website=False)
    def shifts_page(self, **kwargs):
        redir = self._only_manager()
        if redir:
            return redir

        env = request.env
        vals = self._base_values('shifts', kwargs)

        Shift = env['hr.parttime.shift'].sudo()
        Avail = env['hr.parttime.availability'].sudo()
        Emp = env['hr.employee'].sudo()

        approved_avails = Avail.search([('state', '=', 'approved')], order='register_date asc, id desc')
        unscheduled_avails = approved_avails.filtered(
            lambda av: not Shift.search_count(
                [
                    ('employee_id', '=', av.employee_id.id),
                    ('shift_date', '=', av.register_date),
                    ('state', '!=', 'cancelled'),
                ]
                + ([('shift_type', '=', av.shift_slot)] if av.shift_slot in ('morning', 'afternoon', 'evening') else [])
            )
        )
        records = Shift.search([], order='shift_date desc, start_time asc')
        employees = Emp.search([('active', '=', True)], order='name asc')

        vals.update({
            'records': records,
            'employees': employees,
            'type_labels': dict(env['hr.parttime.shift']._fields['shift_type'].selection),
            'state_labels': dict(env['hr.parttime.shift']._fields['state'].selection),
            'approved_avails': unscheduled_avails,
            'slot_labels': dict(env['hr.parttime.availability']._fields['shift_slot'].selection),
        })
        return request.render('cafe_hr_web.page_shifts', vals)

    @http.route('/cafe-hr/shifts/from-availability/<int:avail_id>', type='http', auth='user', methods=['POST'], website=False)
    def shift_create_from_availability(self, avail_id, **post):
        if not request.env.user.has_group('hr.group_hr_user'):
            return self._redirect_with_msg('/cafe-hr/availability', err='Chỉ quản lý/admin mới có quyền xếp ca!')

        av = request.env['hr.parttime.availability'].sudo().browse(avail_id)
        if not av.exists():
            return self._redirect_with_msg('/cafe-hr/shifts', err='Không tìm thấy lịch rảnh này!')
        if av.state != 'approved':
            return self._redirect_with_msg('/cafe-hr/shifts', err='Chỉ có thể xếp ca từ lịch rảnh đã duyệt!')

        defaults = {
            'morning': (7.0, 12.0, 1.0),
            'afternoon': (12.0, 17.0, 1.0),
            'evening': (17.0, 22.5, 1.2),
        }
        chosen_type = post.get('shift_type')
        if chosen_type not in defaults:
            chosen_type = av.shift_slot if av.shift_slot in defaults else 'morning'
        s_def, e_def, c_def = defaults[chosen_type]

        vals = {
            'employee_id': av.employee_id.id,
            'shift_date': av.register_date,
            'shift_type': chosen_type,
            'start_time': s_def,
            'end_time': e_def,
            'shift_coefficient': c_def,
            'note': av.note or '',
            'state': 'confirmed',
        }
        if 'availability_id' in request.env['hr.parttime.shift']._fields:
            vals['availability_id'] = av.id

        try:
            shift = request.env['hr.parttime.shift'].sudo().create(vals)
            if shift.state == 'draft' and hasattr(shift, 'action_confirm'):
                shift.action_confirm()

            type_labels = dict(request.env['hr.parttime.shift']._fields['shift_type'].selection)
            label = type_labels.get(chosen_type, chosen_type)
            return self._redirect_with_msg(
                '/cafe-hr/shifts',
                msg=f'Đã xếp và xác nhận {label} cho {av.employee_id.name} ngày {av.register_date}!'
            )
        except (ValidationError, UserError) as e:
            return self._redirect_with_msg('/cafe-hr/shifts', err=e.args[0])
        except Exception as e:
            return self._redirect_with_msg('/cafe-hr/shifts', err=str(e))

    @http.route('/cafe-hr/shifts/create', type='http', auth='user', methods=['POST'], website=False)
    def shift_create(self, **post):
        if not request.env.user.has_group('hr.group_hr_user'):
            return self._redirect_with_msg('/cafe-hr/availability', err='Chỉ quản lý/admin mới có quyền xếp ca!')

        defaults = {
            'morning': (7.0, 12.0, 1.0),
            'afternoon': (12.0, 17.0, 1.0),
            'evening': (17.0, 22.5, 1.2),
        }
        shift_type = post.get('shift_type') or 'morning'
        s_def, e_def, c_def = defaults.get(shift_type, (7.0, 12.0, 1.0))
        try:
            shift = request.env['hr.parttime.shift'].sudo().create({
                'employee_id': int(post['employee_id']),
                'shift_date': post['shift_date'],
                'shift_type': shift_type,
                'start_time': float(post['start_time']) if post.get('start_time') else s_def,
                'end_time': float(post['end_time']) if post.get('end_time') else e_def,
                'shift_coefficient': float(post['shift_coefficient']) if post.get('shift_coefficient') else c_def,
                'note': post.get('note') or '',
                'state': 'confirmed',
            })
            if shift.state == 'draft' and hasattr(shift, 'action_confirm'):
                shift.action_confirm()

            return self._redirect_with_msg('/cafe-hr/shifts', msg='Đã xếp và xác nhận ca làm việc!')
        except (ValidationError, UserError) as e:
            return self._redirect_with_msg('/cafe-hr/shifts', err=e.args[0])
        except Exception as e:
            return self._redirect_with_msg('/cafe-hr/shifts', err=str(e))

    @http.route('/cafe-hr/shifts/action/<int:rec_id>/<string:act>', type='http', auth='user', methods=['POST'], website=False)
    def shift_action(self, rec_id, act, **post):
        if not request.env.user.has_group('hr.group_hr_user'):
            return self._redirect_with_msg('/cafe-hr/availability', err='Chỉ quản lý/admin mới có quyền cập nhật ca làm việc!')

        rec = request.env['hr.parttime.shift'].sudo().browse(rec_id)
        try:
            if act == 'confirm':
                rec.action_confirm()
            elif act == 'done':
                rec.action_done()
            elif act == 'cancel':
                rec.action_cancel()
            elif act == 'draft':
                rec.action_reset_draft()
            elif act == 'delete':
                rec.unlink()
            return self._redirect_with_msg('/cafe-hr/shifts', msg='Đã cập nhật ca làm việc!')
        except (ValidationError, UserError) as e:
            return self._redirect_with_msg('/cafe-hr/shifts', err=e.args[0])
        except Exception as e:
            return self._redirect_with_msg('/cafe-hr/shifts', err=str(e))

    # ==================== 5. PHIẾU LƯƠNG CA (TV4 + BRIDGE) ====================
    @http.route('/cafe-hr/payslips', type='http', auth='user', website=False)
    def payslips_page(self, **kwargs):
        redir = self._only_manager()
        if redir:
            return redir

        env = request.env
        vals = self._base_values('payslips', kwargs)

        Payslip = env['hr.parttime.payslip'].sudo()
        Emp = env['hr.employee'].sudo()

        vals.update({
            'records': Payslip.search([], order='date_end desc, id desc'),
            'employees': Emp.search([('active', '=', True)], order='name asc'),
            'state_labels': dict(env['hr.parttime.payslip']._fields['state'].selection),
        })
        return request.render('cafe_hr_web.page_payslips', vals)

    @http.route('/cafe-hr/payslips/create', type='http', auth='user', methods=['POST'], website=False)
    def payslip_create(self, **post):
        if not request.env.user.has_group('hr.group_hr_user'):
            return self._redirect_with_msg('/cafe-hr/availability', err='Chỉ quản lý/admin mới có quyền tạo phiếu lương!')
        try:
            emp = request.env['hr.employee'].sudo().browse(int(post['employee_id']))
            rate = float(post['hourly_rate']) if post.get('hourly_rate') else (emp.hourly_wage or 25000.0)
            request.env['hr.parttime.payslip'].sudo().create({
                'employee_id': emp.id,
                'date_start': post['date_start'],
                'date_end': post['date_end'],
                'total_hours': float(post.get('total_hours') or 0),
                'hourly_rate': rate,
                'shift_coefficient': float(post.get('shift_coefficient') or 1.0),
                'bonus': float(post.get('bonus') or 0),
                'deduction': float(post.get('deduction') or 0),
                'note': post.get('note') or '',
            })
            return self._redirect_with_msg('/cafe-hr/payslips', msg='Đã tạo phiếu lương mới!')
        except (ValidationError, UserError) as e:
            return self._redirect_with_msg('/cafe-hr/payslips', err=e.args[0])
        except Exception as e:
            return self._redirect_with_msg('/cafe-hr/payslips', err=str(e))

    @http.route('/cafe-hr/payslips/action/<int:rec_id>/<string:act>', type='http', auth='user', methods=['POST'], website=False)
    def payslip_action(self, rec_id, act, **post):
        if not request.env.user.has_group('hr.group_hr_user'):
            return self._redirect_with_msg('/cafe-hr/availability', err='Chỉ quản lý/admin mới có quyền cập nhật phiếu lương!')
        rec = request.env['hr.parttime.payslip'].sudo().browse(rec_id)
        try:
            if act == 'fetch' and hasattr(rec, 'action_fetch_shifts'):
                rec.action_fetch_shifts()
                return self._redirect_with_msg('/cafe-hr/payslips', msg='Đã tự động lấy dữ liệu ca làm đã hoàn thành!')
            elif act == 'confirm':
                rec.action_confirm()
            elif act == 'paid':
                rec.action_paid()
            elif act == 'draft':
                rec.action_reset_draft()
            elif act == 'delete':
                rec.unlink()
            return self._redirect_with_msg('/cafe-hr/payslips', msg='Đã cập nhật phiếu lương!')
        except (ValidationError, UserError) as e:
            return self._redirect_with_msg('/cafe-hr/payslips', err=e.args[0])
        except Exception as e:
            return self._redirect_with_msg('/cafe-hr/payslips', err=str(e))


class CafeHrWebPreview(http.Controller):

    @http.route('/cafe-hr/payslips/preview', type='http', auth='user', methods=['GET'], csrf=False)
    def preview_payslip_data(self, employee_id=None, date_start=None, date_end=None, **kw):
        """API trả về đơn giá, số ca hoàn thành, tổng giờ và hệ số gia quyền."""
        data = {
            'hourly_rate': 0.0,
            'total_hours': 0.0,
            'shift_coefficient': 1.0,
            'shift_count': 0,
            'base_salary': 0.0,
        }
        try:
            emp_id = int(employee_id) if employee_id else 0
        except (ValueError, TypeError):
            emp_id = 0

        if emp_id:
            emp = request.env['hr.employee'].sudo().browse(emp_id)
            if emp.exists():
                data['hourly_rate'] = emp.hourly_wage or 0.0

        if emp_id and date_start and date_end:
            shifts = request.env['hr.parttime.shift'].sudo().search([
                ('employee_id', '=', emp_id),
                ('shift_date', '>=', date_start),
                ('shift_date', '<=', date_end),
                ('state', '=', 'done'),
            ])
            total_hours = sum(shifts.mapped('duration_hours'))
            weighted = sum(s.duration_hours * s.shift_coefficient for s in shifts)
            coeff = (weighted / total_hours) if total_hours else 1.0

            data['shift_count'] = len(shifts)
            data['total_hours'] = round(total_hours, 2)
            data['shift_coefficient'] = round(coeff, 4)
            data['base_salary'] = round(total_hours * data['hourly_rate'] * coeff, 0)

        return request.make_response(
            json.dumps(data),
            headers=[('Content-Type', 'application/json')],
        )
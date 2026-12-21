# -*- coding: utf-8 -*-
{
    'name': 'Cầu nối Liên thông Dữ liệu Nhân sự Cà phê',
    'version': '17.0.1.0.0',
    'category': 'Human Resources',
    'summary': 'Tự động lấy đơn giá giờ từ hồ sơ NV (TV1) và tổng giờ ca đã hoàn thành (TV3) vào phiếu lương (TV4)',
    'author': 'Nhóm BTL Mã nguồn mở',
    'depends': ['cafe_hr_branch', 'cafe_hr_shift', 'cafe_hr_payslip'],
    'data': [
        'views/payslip_bridge_views.xml',
    ],
    'installable': True,
    'application': False,
    'license': 'LGPL-3',
}
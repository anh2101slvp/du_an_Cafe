# -*- coding: utf-8 -*-
{
    'name': 'Đăng ký & Duyệt Lịch rảnh Part-time',
    'version': '17.0.1.0.0',
    'category': 'Human Resources',
    'summary': 'Cho phép nhân viên đăng ký khung giờ rảnh theo ngày và quản lý duyệt lịch',
    'author': 'Thành viên 2 - Nhóm BTL Mã nguồn mở',
    'depends': ['cafe_hr_base'],
    'data': [
        'security/ir.model.access.csv',
        'views/availability_views.xml',
    ],
    'installable': True,
    'application': False,
    'license': 'LGPL-3',
}
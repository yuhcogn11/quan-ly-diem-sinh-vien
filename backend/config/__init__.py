# Ket noi MySQL bang PyMySQL (thuan Python, cai duoc tren moi may, khong can mysqlclient).
# Neu may da cai mysqlclient thi Django dung mysqlclient, con khong thi dung PyMySQL.
try:
    import MySQLdb  # noqa: F401
except ImportError:
    import pymysql

    # Django 5 yeu cau mysqlclient >= 2.2.1; khai bao phien ban de Django chap nhan PyMySQL
    pymysql.version_info = (2, 2, 1, "final", 0)
    pymysql.install_as_MySQLdb()

# Use mysqlclient when the host can build it; otherwise fall back to pure-Python PyMySQL,
# which installs on any cPanel host without MySQL headers or a compiler.
try:
    import MySQLdb  # noqa: F401
except ImportError:
    import pymysql

    pymysql.version_info = (2, 2, 1, "final", 0)  # Django checks the mysqlclient version
    pymysql.install_as_MySQLdb()

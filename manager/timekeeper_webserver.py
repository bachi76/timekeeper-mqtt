from bottle import route, run, template
import os
from pathlib import Path

"""
A supporting webserver that will serve the config to other client, possibly more in the future.
Note that the config file should either contain only non-sensitive data and/or be accessible in a protected network only
"""


@route('/config')
def config():
    try:
        with open('../conf/config.py') as f:
            cfg = f.readlines()
            print(cfg)
            return cfg
    except Exception as e:
        print("Error while trying to serve config.py to client: ", e)
        return 404


# Quick startup test

print("Working dir: ", os.getcwd())
path = '../conf/config.py'

Path("/path/to/file")
if Path(path).is_file():
    print("Config file accessible")
else:
    print("ERROR: Config file not accessible in {}!".format(path))

run(host='localhost', port=9999)

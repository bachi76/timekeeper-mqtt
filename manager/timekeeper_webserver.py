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
relpath = '../conf/config.py'

path = os.path.join(os.path.dirname(__file__), relpath)
if Path(path).is_file():
    print("Config file accessible")
else:
    print("ERROR: Config file not accessible in {}!".format(path))

run(host='0.0.0.0', port=9999)

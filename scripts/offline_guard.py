"""Launch the replay server with Python outbound socket access denied except loopback."""
import runpy
import sys
from pathlib import Path

sys.path.insert(0,str(Path(__file__).resolve().parents[1]))


def audit(event, args):
    if event == 'socket.connect':
        address = args[1]
        if isinstance(address, tuple) and address[0] not in {'127.0.0.1', '::1', 'localhost'}:
            raise PermissionError('Offline guard denied outbound socket')


sys.addaudithook(audit)
sys.argv=['cascade','web','--replay',*sys.argv[1:]]
runpy.run_module('cascade.cli',run_name='__main__')

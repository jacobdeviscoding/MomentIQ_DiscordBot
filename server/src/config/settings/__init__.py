from environs import Env

env = Env()
env.read_env()

from .base import *

if env.str("ENV") == "prod":
    from .prod import *
elif env.str("ENV") == "dev":
    from .dev import *


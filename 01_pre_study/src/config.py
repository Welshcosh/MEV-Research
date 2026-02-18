import os
from dotenv import load_dotenv

BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
ENV_PATH = os.path.join(BASE_DIR, ".env")
load_dotenv(dotenv_path=ENV_PATH)

RPC_URL = os.getenv("RPC_URL")
if not RPC_URL:
    raise RuntimeError("RPC_URL is not set. Please define it in your .env file.")

CHAIN_ID = 1

UNISWAP_V2_USDC_WETH_POOL = "0xB4e16d0168e52d35CaCD2c6185b44281Ec28C9Dc"

START_BLOCK = None
END_BLOCK = None

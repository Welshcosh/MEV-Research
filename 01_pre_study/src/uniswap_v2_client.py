from web3 import Web3
from config import RPC_URL, UNISWAP_V2_USDC_WETH_POOL


UNISWAP_V2_PAIR_ABI = [
    {
        "constant": True,
        "inputs": [],
        "name": "getReserves",
        "outputs": [
            {"internalType": "uint112", "name": "_reserve0", "type": "uint112"},
            {"internalType": "uint112", "name": "_reserve1", "type": "uint112"},
            {"internalType": "uint32", "name": "_blockTimestampLast", "type": "uint32"},
        ],
        "payable": False,
        "stateMutability": "view",
        "type": "function",
    }
]

w3 = Web3(Web3.HTTPProvider(RPC_URL))


def get_reserves_at_block(block_number: int):
    pair = w3.eth.contract(
        address=Web3.to_checksum_address(UNISWAP_V2_USDC_WETH_POOL),
        abi=UNISWAP_V2_PAIR_ABI,
    )
    reserve0, reserve1, ts = pair.functions.getReserves().call(
        block_identifier=block_number
    )
    return reserve0, reserve1, ts


def get_weth_price_usd_at_block(block_number: int) -> float:
    reserve0, reserve1, _ = get_reserves_at_block(block_number)

    usdc_decimals = 6
    weth_decimals = 18

    usdc = reserve0 / (10 ** usdc_decimals)
    weth = reserve1 / (10 ** weth_decimals)

    if weth == 0:
        raise ValueError("WETH reserve is zero, cannot compute price.")

    price_weth_usdc = usdc / weth
    return price_weth_usdc


if __name__ == "__main__":
    latest_block = w3.eth.block_number
    target_block = latest_block - 10
    price = get_weth_price_usd_at_block(target_block)
    print(f"WETH price (approx) at block {target_block}: {price} USDC")

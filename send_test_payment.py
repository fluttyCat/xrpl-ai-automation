import os
from dotenv import load_dotenv

from xrpl.clients import JsonRpcClient
from xrpl.wallet import Wallet
from xrpl.models.transactions import Payment
from xrpl.transaction import autofill, sign, submit_and_wait
from xrpl.utils import xrp_to_drops


load_dotenv()

XRPL_RPC_URL = os.getenv("XRPL_RPC_URL")
XRPL_SECRET = os.getenv("XRPL_SECRET")
XRPL_RECEIVER = os.getenv("XRPL_RECEIVER")

client = JsonRpcClient(XRPL_RPC_URL)

wallet = Wallet.from_seed(XRPL_SECRET)

payment = Payment(
    account=wallet.classic_address,
    destination=XRPL_RECEIVER,
    amount=xrp_to_drops(1),
)

prepared = autofill(payment, client)
signed = sign(prepared, wallet)
result = submit_and_wait(signed, client)

print(result)
print("Payment sent from:", wallet.classic_address)
print("Payment sent to:", XRPL_RECEIVER)

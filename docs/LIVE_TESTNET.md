# Live Bittensor testnet shadow epoch

Proof of Useful Agent now reads real Bittensor testnet state without a wallet.
It calls the public testnet endpoint `wss://test.finney.opentensor.ai:443`
through the same host JSON RPC interface, reads the current header and runtime,
then decodes `NeuronInfoRuntimeApi_get_neurons_lite` SCALE data locally.

## Commands

```bash
python3 src/bittensor_adapter.py --netuid 1 --summary
python3 src/bittensor_adapter.py --netuid 1 --shadow-utility '{"0":73.745175,"1":37.336646}'
```

The first command returns the live block, runtime spec, neuron count,
validator permit count, payload size and SHA256 fingerprint, plus top stake
and incentive rows. The second command compares proposed utility shares with
live incentive shares and emits normalized u16 weights in dry run mode.

## Safety boundary

This is a shadow epoch. It does not load keys, register a neuron, claim test
TAO, or sign `set_weights`. A real weight update still needs an owned or
authorized subnet, a registered validator hotkey with permit and stake, test
TAO for fees, and a separate human approval before signing.

## Why this matters

Validators can inspect exactly which live subnet snapshot a proposed weight
vector was computed from. The payload fingerprint binds the shadow epoch to a
specific metagraph lite response, while consumer receipts explain why each
miner earned utility and why duplicate work earned zero.

# Polymarket V1 (CTF) + Protocol V2 contracts, verified event topics, and sample methodology

> **Want this run on your own wallets ($0 upfront)?** Send 3–20 public `0x...` Polymarket wallets via **[private email (`tibo95271@gmail.com`)](mailto:tibo95271@gmail.com?subject=Free%203-wallet%20V1%2BV2%20reconciliation%20sample&body=Wallets%20%283-20%2C%20one%200x...%20address%20per%20line%29%3A%0A%0A%0AScope%3A%20SKU-A%20V1%2BV2%20wallet%20ledger%20%28%2449%2F%24149%20USDC%29%20%7C%20SKU-B%20Maker%20rebate%20%26%20fee%20audit%20%28%2429%2F%2499%20USDC%29%0A)** or **[2-field GitHub Issue](https://github.com/tibo-official/polyedge-audit/issues/new?template=00-free-10-row-sample.yml&title=%5BFree+10-row+sample%5D%3A+V1%2BV2+3-wallet+reconciliation+diff)** (public). We reply with a block-pinned V1+V2 diff sample first; full one-off packs below ([Section 7](#7-request-a-free-3-wallet-custom-sample-0-upfront--batch-packs)).

- Cutoff: Polygon block **99,896,864** (block hash `0x0ab555be926ec8961b7a8f72d81b4c0f34e76dc4d48476c84552d365d5e48ad1`), **2026-12-29T13:27:09Z**. Every sampled receipt is at or below this block.
- RPC: `https://polygon-bor-rpc.publicnode.com` (head + recent receipts). It returns `Archive requests require a personal token` for older receipts, so the verifier falls back to `https://polygon.drpc.org` for those. No `eth_getLogs` range scans were used. Only `eth_blockNumber`, `eth_getBlockByNumber` and `eth_getTransactionReceipt` on 28 distinct sampled transactions.
- Contract addresses come from `https://docs.polymarket.com/resources/contracts.md` (the `contract-addresses.md` URL redirects there). Event semantics come from `resources/onchain-position-data.md`, the rollout dates from `migrate/polymarket-v2/overview.md`, and the rebate rules from `programs/maker-rebates.md`.
- Event names: a topic0 gets a name only if `keccak256(signature)` equals the observed topic0. `reproduce_samples.py` re-hashes every label. Topics whose signature we could not confirm stay marked `unlabeled`.

## 1. Contract map (Polygon, chain id 137)

| System | Contract | Address | Seen in sampled receipts |
|---|---|---|---|
| V1 position system (CTF) | Conditional Tokens (ERC-1155 ledger) | `0x4D97DCd97eC945f40cF65F87097ACe5EA0476045` | yes |
| V1 | CTF Exchange (order domain version "2") | `0xE111180000d2663C0091e4f400237545B87B996B` | yes |
| V1 | Neg Risk CTF Exchange | `0xe2222d279d744050d28e00520010520000310F59` | yes |
| V1 | Neg Risk Adapter | `0xd91E80cF2E7be2e162c6513ceD06f1dD0dA35296` | yes |
| V1 legacy exchanges (from Jon-Becker/prediction-market-analysis#35 and warproxxx/poly_data#45, not re-verified here) | CTF Exchange / NegRisk CTF Exchange | `0x4bFb41d5…` / `0xC5d563A36AE78145C45a50134d48A1215220f80a` | no (none in sample window) |
| Protocol V2 | PositionManager (ERC-1155 ledger) | `0x006F54F7f9A22e0000CC2AB60031000000ae9fEF` | yes |
| Protocol V2 | ExchangeV3 (order domain version "3") | `0xe3333700cA9d93003F00f0F71f8515005F6c00Aa` | yes |
| Protocol V2 | Router (split / merge / convert / redeem) | `0x12121212006e4CD160D18e3f00711DA5c3372600` | yes |
| Protocol V2 | BinaryModule / NegRiskModule / CombinatorialModule | `0x1000008dD9001B968442c1000017eaE6E0dA00Ba` / `0x200000900045e3B6259600682756002200028933` / `0x30000034706C7d8e12009DAB006Be20000c031A8` | yes / yes / yes |
| Protocol V2 | AutoRedeemer | `0xa1200000d0002264C9a1698e001292D00E1b00af` | yes |
| Collateral | pUSD CollateralToken | `0xC011a7E12a19f7B1f670d46F03B03f3342E82DFB` | yes |
| Collateral | CtfCollateralAdapter / NegRiskCtfCollateralAdapter | `0xAdA100Db00Ca00073811820692005400218FcE1f` / `0xadA2005600Dec949baf300f4C6120000bDB6eAab` | no / yes |

## 2. Observed topic0 per contract (all sampled receipts)

| contract | address | topic0 | event (keccak-verified) | logs |
|---|---|---|---|---:|
| Polygon POL system token (gas fee log) | `0x0000000000000000000000000000000000001010` | topic0 `0x4dfe1bbbcf077ddc3e01291eea2d5c70c2b422b415d95645b9adcfd678cb1d63` | `LogFeeTransfer(address,address,address,uint256,uint256,uint256,uint256,uint256)` | 31 |
| Polygon POL system token (gas fee log) | `0x0000000000000000000000000000000000001010` | topic0 `0xe6497e3ee548a3372136af2fcb0696db31fc6cf20260707645068bd3fe97f3c4` | `LogTransfer(address,address,address,uint256,uint256,uint256,uint256,uint256)` | 9 |
| ERC-4337 EntryPoint v0.7 | `0x0000000071727de22e5e9d8baf0edac6f37da032` | topic0 `0x49628fd1471006c1482da88028e9ce4dbb080b815c9b0344d39e5a8e6ec1419f` | `UserOperationEvent(bytes32,address,address,uint256,bool,uint256,uint256)` | 9 |
| ERC-4337 EntryPoint v0.7 | `0x0000000071727de22e5e9d8baf0edac6f37da032` | topic0 `0xbb47ee3e183a558b1a2ff0874b079f3fc5478b7454eacf2bfc5af2ff5878f972` | `BeforeExecution()` | 9 |
| PositionManager (Protocol V2 ledger) | `0x006f54f7f9a22e0000cc2ab60031000000ae9fef` | topic0 `0xc3d58168c5ae7397731d063d5bbf3d657854427343f4c083240f7aacaa2d0f62` | `TransferSingle(address,address,address,uint256,uint256)` | 849 |
| BinaryModule (Protocol V2) | `0x1000008dd9001b968442c1000017eae6e0da00ba` | topic0 `0x4fd474b703f46b453536518b4cbc159dfbea6fd663233763d321a9bc8ccdf97f` | unlabeled (signature not verified) | 60 |
| AutoRedeemer (Protocol V2) | `0xa1200000d0002264c9a1698e001292d00e1b00af` | topic0 `0xeebddeddf4ae1ee54a48517af27958e7666d69c7ba2e3e7c2b0ff87ef5f4491e` | `Redemption(address,uint256,uint256)` | 103 |
| pUSD CollateralToken | `0xc011a7e12a19f7b1f670d46f03b03f3342e82dfb` | topic0 `0xddf252ad1be2c89b69c2b068fc378daa952ba7f163c4a11628f55a4df523b3ef` | `Transfer(address,address,uint256)` | 3841 |
| BinaryModule (Protocol V2) | `0x1000008dd9001b968442c1000017eae6e0da00ba` | topic0 `0xb6a6b8b17a43b07b9359dd12d304e42077eede9e672f8646144842c8604582a4` | unlabeled (signature not verified) | 3 |
| ExchangeV3 (Protocol V2) | `0xe3333700ca9d93003f00f0f71f8515005f6c00aa` | topic0 `0x174b3811690657c217184f89418266767c87e4805d09680c39fc9c031c0cab7c` | `OrdersMatched(bytes32,address,uint8,uint256,uint256,uint256)` | 5 |
| ExchangeV3 (Protocol V2) | `0xe3333700ca9d93003f00f0f71f8515005f6c00aa` | topic0 `0x487a6267199416c0bbe78f0070d5c682db17b3e67707eb5c8f60c449fc82e336` | unlabeled (signature not verified) | 9 |
| ExchangeV3 (Protocol V2) | `0xe3333700ca9d93003f00f0f71f8515005f6c00aa` | topic0 `0x55bb3cade9d43b798a4fe5ffdd05024b2d7870df53920673bfc7e68047cd0ab1` | `FeeCharged(address,uint256)` | 5 |
| ExchangeV3 (Protocol V2) | `0xe3333700ca9d93003f00f0f71f8515005f6c00aa` | topic0 `0xd543adfd945773f1a62f74f0ee55a5e3b9b1a28262980ba90b1a89f2ea84d8ee` | `OrderFilled(bytes32,address,address,uint8,uint256,uint256,uint256,uint256,bytes32,bytes32)` | 57 |
| USDC.e (bridged) | `0x2791bca1f2de4661ed88a30c99a7a9449aa84174` | topic0 `0x8c5be1e5ebec7d5bd14f71427d1e84f3dd0314c0f7b2291e5b200ac8c7c3b925` | `Approval(address,address,uint256)` | 52 |
| USDC.e (bridged) | `0x2791bca1f2de4661ed88a30c99a7a9449aa84174` | topic0 `0xddf252ad1be2c89b69c2b068fc378daa952ba7f163c4a11628f55a4df523b3ef` | `Transfer(address,address,uint256)` | 195 |
| Conditional Tokens (CTF, V1 ledger) | `0x4d97dcd97ec945f40cf65f87097ace5ea0476045` | topic0 `0x2682012a4a4f1973119f1c9b90745d1bd91fa2bab387344f044cb3586864d18d` | `PayoutRedemption(address,address,bytes32,bytes32,uint256[],uint256)` | 40 |
| Conditional Tokens (CTF, V1 ledger) | `0x4d97dcd97ec945f40cf65f87097ace5ea0476045` | topic0 `0x4a39dc06d4c0dbc64b70af90fd698a233a518aa5d07e595d983b8c0526c8f7fb` | `TransferBatch(address,address,address,uint256[],uint256[])` | 109 |
| Conditional Tokens (CTF, V1 ledger) | `0x4d97dcd97ec945f40cf65f87097ace5ea0476045` | topic0 `0xc3d58168c5ae7397731d063d5bbf3d657854427343f4c083240f7aacaa2d0f62` | `TransferSingle(address,address,address,uint256,uint256)` | 109 |
| AutoRedeemer (Protocol V2) | `0xa1200000d0002264c9a1698e001292d00e1b00af` | topic0 `0xb434294b5904213c83a167af0068ab82637c6fd4fac945e2abc74ed8d3f4d52a` | `BinaryRedemption(address,bytes32,uint256)` | 40 |
| pUSD CollateralToken | `0xc011a7e12a19f7b1f670d46f03b03f3342e82dfb` | topic0 `0xc00a5c84859ae82a7f5e6a2773283fb525335d5b3195f61174aa1ecc7e15dd84` | unlabeled (signature not verified) | 56 |
| Conditional Tokens (CTF, V1 ledger) | `0x4d97dcd97ec945f40cf65f87097ace5ea0476045` | topic0 `0x2e6bb91f8cbcda0c93623c54d0403a43514fabc40084ec96b6d5379a74786298` | `PositionSplit(address,address,bytes32,bytes32,uint256[],uint256)` | 4 |
| pUSD CollateralToken | `0xc011a7e12a19f7b1f670d46f03b03f3342e82dfb` | topic0 `0x18b42b684d0b621cc609f4d888916e5ed9e934a476259ec1c11ec116f2b9aa7f` | unlabeled (signature not verified) | 4 |
| CTF Exchange (V1 position system, order domain v2) | `0xe111180000d2663c0091e4f400237545b87b996b` | topic0 `0x174b3811690657c217184f89418266767c87e4805d09680c39fc9c031c0cab7c` | `OrdersMatched(bytes32,address,uint8,uint256,uint256,uint256)` | 3 |
| CTF Exchange (V1 position system, order domain v2) | `0xe111180000d2663c0091e4f400237545b87b996b` | topic0 `0x55bb3cade9d43b798a4fe5ffdd05024b2d7870df53920673bfc7e68047cd0ab1` | `FeeCharged(address,uint256)` | 3 |
| CTF Exchange (V1 position system, order domain v2) | `0xe111180000d2663c0091e4f400237545b87b996b` | topic0 `0xd543adfd945773f1a62f74f0ee55a5e3b9b1a28262980ba90b1a89f2ea84d8ee` | `OrderFilled(bytes32,address,address,uint8,uint256,uint256,uint256,uint256,bytes32,bytes32)` | 46 |
| NegRiskModule (Protocol V2) | `0x200000900045e3b6259600682756002200028933` | topic0 `0xb6a6b8b17a43b07b9359dd12d304e42077eede9e672f8646144842c8604582a4` | unlabeled (signature not verified) | 2 |
| BinaryModule (Protocol V2) | `0x1000008dd9001b968442c1000017eae6e0da00ba` | topic0 `0xf233f7be4ce81130a78e8eb2fa626497586c56094d27bfec2e196471e9c60301` | unlabeled (signature not verified) | 48 |
| Router (Protocol V2) | `0x12121212006e4cd160d18e3f00711da5c3372600` | topic0 `0x8eb905ea8eb4589289705df45fe31e6d4a35385a223b60c259691cc86dbfb982` | unlabeled (signature not verified) | 144 |
| NegRiskModule (Protocol V2) | `0x200000900045e3b6259600682756002200028933` | topic0 `0xf233f7be4ce81130a78e8eb2fa626497586c56094d27bfec2e196471e9c60301` | unlabeled (signature not verified) | 96 |
| unlisted | `0x3a3bd7bb9528e159577f7c2e685cc81a765002e2` | topic0 `0xddf252ad1be2c89b69c2b068fc378daa952ba7f163c4a11628f55a4df523b3ef` | `Transfer(address,address,uint256)` | 28 |
| Conditional Tokens (CTF, V1 ledger) | `0x4d97dcd97ec945f40cf65f87097ace5ea0476045` | topic0 `0x6f13ca62553fcc2bcd2372180a43949c1e4cebba603901ede2f4e14f36b282ca` | `PositionsMerge(address,address,bytes32,bytes32,uint256[],uint256)` | 34 |
| unlisted | `0xad5353afe30c2da57709e2704ef3ccdcf67eef24` | topic0 `0x442e715f626346e8c54381002da614f62bee8d27386535b2521ec8540898556e` | unlabeled (signature not verified) | 3 |
| unlisted | `0xad5353afe30c2da57709e2704ef3ccdcf67eef24` | topic0 `0x66753cd2356569ee081232e3be8909b950e0a76c1f8460c3a5e3c2be32b11bed` | unlabeled (signature not verified) | 3 |
| NegRiskCtfCollateralAdapter | `0xada2005600dec949baf300f4c6120000bdb6eaab` | topic0 `0x08c15f31e413dbd9bbd3b4c01b191db840e1657ab4f8d1d7d448a9a5083ba255` | unlabeled (signature not verified) | 12 |
| Neg Risk Adapter (V1) | `0xd91e80cf2e7be2e162c6513ced06f1dd0da35296` | topic0 `0xba33ac50d8894676597e6e35dc09cff59854708b642cd069d21eb9c7ca072a04` | `PositionsMerge(address,bytes32,uint256)` | 13 |
| NegRiskModule (Protocol V2) | `0x200000900045e3b6259600682756002200028933` | topic0 `0x4fd474b703f46b453536518b4cbc159dfbea6fd663233763d321a9bc8ccdf97f` | unlabeled (signature not verified) | 40 |
| CombinatorialModule (Protocol V2) | `0x30000034706c7d8e12009dab006be20000c031a8` | topic0 `0x4fd474b703f46b453536518b4cbc159dfbea6fd663233763d321a9bc8ccdf97f` | unlabeled (signature not verified) | 3 |
| Neg Risk CTF Exchange (V1 position system) | `0xe2222d279d744050d28e00520010520000310f59` | topic0 `0x174b3811690657c217184f89418266767c87e4805d09680c39fc9c031c0cab7c` | `OrdersMatched(bytes32,address,uint8,uint256,uint256,uint256)` | 2 |
| Neg Risk CTF Exchange (V1 position system) | `0xe2222d279d744050d28e00520010520000310f59` | topic0 `0x55bb3cade9d43b798a4fe5ffdd05024b2d7870df53920673bfc7e68047cd0ab1` | `FeeCharged(address,uint256)` | 2 |
| Neg Risk CTF Exchange (V1 position system) | `0xe2222d279d744050d28e00520010520000310f59` | topic0 `0xd543adfd945773f1a62f74f0ee55a5e3b9b1a28262980ba90b1a89f2ea84d8ee` | `OrderFilled(bytes32,address,address,uint8,uint256,uint256,uint256,uint256,bytes32,bytes32)` | 17 |
| Neg Risk Adapter (V1) | `0xd91e80cf2e7be2e162c6513ced06f1dd0da35296` | topic0 `0xbbed930dbfb7907ae2d60ddf78345610214f26419a0128df39b6cc3d9e5df9b0` | `PositionSplit(address,bytes32,uint256)` | 1 |
| unlisted | `0xdd8db71ce3be8d71ff148b2163d64da181a29e8b` | topic0 `0x0be934154273ab5bf3a024f88561955bee89ea6d9aac33477620b101ca5704d9` | unlabeled (signature not verified) | 106 |

Key facts from these receipts:

- **One `OrderFilled` topic, three exchanges.** topic0 `0xd543adfd945773f1a62f74f0ee55a5e3b9b1a28262980ba90b1a89f2ea84d8ee` = `OrderFilled(bytes32,address,address,uint8,uint256,uint256,uint256,uint256,bytes32,bytes32)` is emitted by CTF Exchange `0xE111…996B`, Neg Risk CTF Exchange `0xe222…0F59` **and** Protocol V2 ExchangeV3 `0xe333…00Aa`. The same holds for `OrdersMatched` (`0x174b3811…`) and `FeeCharged(address,uint256)` (`0x55bb3cad…`). Filtering by topic0 alone mixes the two position systems. Filtering by a single exchange address drops the others.
- **Two ERC-1155 ledgers.** Balances move through `TransferSingle` (`0xc3d58168…`) on Conditional Tokens for V1 and on PositionManager for V2. In a V2 fill, `tokenId` is a V2 `positionId`, with `moduleId = id >> 248` (1 binary, 2 neg-risk, 3 combinatorial).
- **Neg-risk V1 fills** settle on `0xe222…0F59`. Examples: tx hash `0x048c9a9b1478a20f290993d3f19d6718c19ea6923de4c1c03591cc3bd66dcc9f` (block 99,896,103, "Will the Bank of Korea make no change to the base rate at th") and tx hash `0x4989183871a89a2833c5266c7a40c48b2099544a8c91f6aa3cc49331fe60f823` (block 98,702,858), with Neg Risk Adapter `PositionSplit`/`PositionsMerge` in the same receipt.
- **Neg-risk V2 fills** settle on ExchangeV3 + NegRiskModule + PositionManager, for example tx hash `0x9a09a37c1bddff242a7565069a4cb4aad2be40176b003729213c2e2bb2c3d7e7` (block 99,896,430).
- **V2 redemptions** run through AutoRedeemer (`Redemption(address,uint256,uint256)` and `BinaryRedemption(address,bytes32,uint256)`) and PositionManager burns, for example tx hash `0xc572cb1fea34258e947e6de25152e0482a2675cdc4b048bf18726d1564ef3f02`.
- **Mixed batch.** Tx hash `0x7cdb92239f56b42124d912b0b404885e053837e6808ac8723d2984d5c7bb32fb` (block 99,896,121) is one Router call that merged V1 CTF, V2 binary and V2 neg-risk positions together (417 logs).
- **One API-vs-chain mismatch out of 26 sampled (wallet, activity type) receipts.** `/v2/activity` labels `REDEEM` tx hash `0xd338073f02c7942c82b5093afa4257ce3da584dcd35ca49e30e7677de09d82ef` with a CTF-shaped condition id. On chain it executed through PositionManager + CombinatorialModule, with no Conditional Tokens log. The docs warn that "a CTF market can also appear as a leg in a PositionManager workflow". Classify by the emitting ledger, not by the shape of the id.

## 3. Why V1-only pipelines miss trades and why `/v2/positions` PnL disagrees

1. Since the Protocol V2 rollout (Phase 1 on 2026-11-23, Phase 2 on 2026-12-01 for new crypto, finance, commodities and weather markets, Phase 3 from 2026-12-02 for new major-sports games), new markets trade on ExchangeV3 `0xe333…` and hold balances in PositionManager `0x006F…`. An indexer that listens only to `0xE111…`/`0xe222…` (or the legacy `0x4bFb…`/`0xC5d5…` with the old V1 topic `0xd0a08e8c…`) silently drops every V2 fill, split, merge, conversion and redemption. Existing CTF markets keep trading on V1, so a wallet is usually split across both systems.
2. V2 resolution is a parts-per-million result vector (denominator 1,000,000, `ConditionResolved` on BinaryModule/NegRiskModule). CTF uses `payoutNumerators / payoutDenominator`. Fractional payouts must be handled per system.
3. `/v2/positions` returns open or redeemable rows. Positions that were already redeemed are no longer in it. Summing `total_pnl` over the endpoint therefore reflects whatever is still held or unredeemed (for two wallets below, mostly losing rows marked `REDEEMABLE` at `current_value = 0`), and it does not equal leaderboard PnL. `0xad53…ef24` was capped at the first 2,500 position rows (5 pages × 500). Use a cash-flow ledger for PnL. Use positions only for the open-inventory snapshot.

| wallet | leaderboard month PnL | `/v2/positions` rows | positions total_pnl (all modules) | V1-only positions total_pnl | delta |
|---|---:|---:|---:|---:|---:|
| `0x4924…3782` | 2,174,819.95 | 95 | -5,686,970.98 | -4,094,565.04 | -1,592,405.94 |
| `0xad53…ef24` | 4,028,177.27 | 2,500 | 165,157.63 | 166,428.71 | -1,271.08 |
| `0x0f6f…d977` | 1,992,715.38 | 50 | -8,905,163.83 | -8,184,803.32 | -720,360.51 |

## 4. SKU-A sample: 3 wallets, V1-only vs reconciled cash flow

Wallets came from `/v2/leaderboard?sort_by=PNL&time_period=month`, ranks 1, 3 and 4. They were chosen because their newest activity touches both systems. Account88888 (`0x7f69983eb28245bba0d5083502a78744a8f66162`) was checked and excluded: its newest 600 rows are all V1 CTF or rebate rows, the latest at 2026-08-25T00:45:10Z, which is before the V2 rollout.

| wallet | window (newest 600 `/v2/activity` rows) | V1 CTF rows | V1-only naive cash flow | V2 rows (binary / neg-risk) | V2 cash flow | rebate+reward rows / cash | reconciled cash flow | missed by V1-only | sample receipts matched |
|---|---|---:|---:|---:|---:|---:|---:|---:|---:|
| `0x492442eab586f242b53bda933fd5de859c8a3782` | 2026-11-15T22:12 → 2026-12-29T04:01 | 359 | 466,178.47 | 202 / 0 | 1,059,986.82 | 39 / 109,217.45 | 1,635,382.74 | 1,169,204.27 | 6/6 |
| `0xad5353afe30c2da57709e2704ef3ccdcf67eef24` | 2026-12-29T10:08 → 2026-12-29T13:16 | 205 | 3,869.13 | 155 / 239 | 4,464.74 | 1 / 820.32 | 9,154.19 | 5,285.06 | 9/10 |
| `0x0f6f76ced62a911bccef92f50faaff143854d977` | 2026-10-27T17:52 → 2026-12-22T02:49 | 390 | -273,527.75 | 116 / 65 | 1,872,905.24 | 29 / 50,513.70 | 1,649,891.19 | 1,923,418.94 | 8/8 |

How the columns are computed:

- **Window.** The newest 600 `/v2/activity` rows per wallet (3 cursor pages × 200). This is not the wallet's lifetime.
- **System.** Assigned from the condition id: V2 ids carry the module byte and zero reserved bits 40–103. It was then checked against the emitting ledger in the sampled receipts (match column).
- **Cash flow.** BUY = −usdc, SELL = +usdc, SPLIT = −usdc, MERGE / REDEEM / REWARD / MAKER_REBATE / TAKER_REBATE = +usdc, CONVERSION = 0. "Naive" means no mark-to-market of open inventory.
- **Missed by V1-only** = V2 cash flow + rebate/reward cash flow. Rebates are paid as plain pUSD transfers that carry no condition id.

## 5. SKU-B sample: 3 high-volume makers vs the $200,000 maker weighted volume threshold

Sources:

- Tier, `rebate_bps` and `wv_30d` come from `POST https://gamma-api.polymarket.com/v1/maker-tier/tiers`.
- Payouts come from `/v2/activity?type=MAKER_REBATE|REWARD|TAKER_REBATE&start=<cutoff−30d>`.
- Daily per-condition rebates come from `GET https://clob.polymarket.com/rebates/current`.

The threshold, tiers and `wV = C × p × (1 − p)` are taken from `maker-rebates.md`.

| wallet | 30d leaderboard volume | 30d maker weighted volume (`wV`) | tier / rebate | MAKER_REBATE payouts (30d) | last payout | liquidity rewards (30d) |
|---|---:|---:|---|---:|---|---:|
| `0x821dab0565ebf5b327f51db06223fdcfe01acf16` | 291,935,356 | 18,886,603 | 4 / 1500 bps | 30 = 141,649.49 pUSD | 2026-12-29T00:45 | 20 = 25,450.36 pUSD |
| `0x4bff30af91642dc7d2b19a8664378fe55c45fc26` | 51,982,052 | 618,359 | 1 / 300 bps | 18 = 947.74 pUSD | 2026-12-29T00:45 | 4 = 28.67 pUSD |
| `0x84cfffc3f16dcc353094de30d4a45226eccd2f63` | 55,001,422 | 129,504 | 0 / 0 bps | 23 = 184.73 pUSD | 2026-12-26T00:45 | 0 = 0.00 pUSD |

What the sample shows:

- **Raw volume overstates `wV` by 15× to 425×.** The `wV`/volume ratios are 0.0647, 0.0119 and 0.0024. The tier depends on `wV` of maker fills only. `0x84cf…2f63` traded 55,001,422 USDC in 30d, yet its `wV` is 129,504, below 200,000, so today's tier is 0.
- **That tier-0 wallet was still paid recently.** It received 23 daily MAKER_REBATE payouts (184.73 pUSD), the last at 2026-12-26T00:45:02Z. `/rebates/current` returns no rows for 2026-12-27 and 2026-12-28. The tier endpoint only exposes the newest snapshot, so the date it fell below the threshold is not observable from public data.
- **Every payout amount matches on chain.** Each sampled payout tx is a pUSD `Transfer` to the wallet whose amount equals the API's `usdc_size` exactly (5/5).
- **No 0%-fee fills in the sampled trades.** All sampled recent trade rows were in fee-enabled markets: 600 of 600, using Gamma `feesEnabled` + `feeSchedule.rate`. `/v2/activity` does not expose maker or taker side. `sampled_fee_equivalent_usdc` is therefore an upper bound, computed as if every sampled fill were maker-side.
- **Market `rebateRate` is not your rate.** Gamma `feeSchedule` on the sampled sports markets carries `rebateRate: 0.15`. That is the tier-4 rate, not what a tier 0–3 maker is paid.

## 6. Reproduce

```bash
PYTHONDONTWRITEBYTECODE=1 python3 -B reproduce_samples.py                # offline integrity + keccak labels
PYTHONDONTWRITEBYTECODE=1 python3 -B reproduce_samples.py --verify-live  # re-fetch every sampled receipt
```

## 7. Request a free 3-wallet custom sample ($0 upfront) & batch packs

Send 3–20 public `0x...` Polymarket wallet addresses (or copy-trading / market-making cohorts). We run and return a block-pinned V1+V2 reconciliation or maker-rebate sample **first at $0**, and you decide afterwards whether you want the full batch export.

- **Private email (no GitHub account needed, best for private wallet lists):** [tibo95271@gmail.com](mailto:tibo95271@gmail.com?subject=Free%203-wallet%20V1%2BV2%20reconciliation%20sample&body=Wallets%20%283-20%2C%20one%200x...%20address%20per%20line%29%3A%0A%0A%0AScope%3A%20SKU-A%20V1%2BV2%20wallet%20ledger%20%28%2449%2F%24149%20USDC%29%20%7C%20SKU-B%20Maker%20rebate%20%26%20fee%20audit%20%28%2429%2F%2499%20USDC%29%0A)
- **GitHub Issue (2 fields, ~10 seconds, public thread):** [open a free sample request](https://github.com/tibo-official/polyedge-audit/issues/new?template=00-free-10-row-sample.yml&title=%5BFree+10-row+sample%5D%3A+V1%2BV2+3-wallet+reconciliation+diff)

### One-off batch packs (multi-chain USDC / USDT, no subscription)

- **SKU-A — V1+V2 migration-safe wallet ledger & `/v2/positions` reconciliation pack (`Parquet` + `CSV` + `JSON` + optional Koinly Universal CSV export):**
  - **`$49 USDC`** (`<=25` wallets, one-off) · **`$149 USDC`** (`<=250` wallets, includes 30-day daily refresh).
  - Covers V1 `CTF` (`CTF Exchange` + `Neg Risk CTF Exchange` + `Neg Risk Adapter`) and Protocol V2 (`PositionManager` + `ExchangeV3` + `Router` + `AutoRedeemer` + `Binary/NegRisk/Combinatorial` modules) splits, merges, conversions, redemptions, and a separate `pUSD` rebate/reward column, stamped with Polygon cutoff block height and backed by a **30-day free re-run guarantee** if Polymarket updates contracts again.
- **SKU-B — Maker fee & `$200,000` weighted-volume (`wV`) rebate tier audit:**
  - **`$29 USDC`** (automated wallet report) · **`$99 USDC`** (full category fee, markout, multi-leg `ExchangeV3` `FeeCharged` attribution & on-chain `pUSD` rebate payout reconciliation).
- **Settlement:** Multi-chain `USDC` / `USDT` (Polygon, Base, Arbitrum, Solana, Tron) — point-to-point quote issued after you verify your free 3-wallet sample.

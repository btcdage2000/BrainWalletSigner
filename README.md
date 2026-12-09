# 比特币离线交易签名工具

**Bitcoin Offline Transaction Signer · BrainWalletSigner · HTML Edition**  
**当前版本 / Current version: V0.8.17**  
**作者 / Author: 达哥（[@btcdage](https://github.com/btcdage2000)）**

> **一个 HTML 文件，完成 PSBT 交易核对与离线签名。**  
> 不查询区块链、不连接广播服务器、不要求安装 Python。私钥只在离线签名设备上使用。
>
> **One self-contained HTML file for reviewing and signing PSBT transactions offline.**  
> No blockchain lookups, no transaction broadcasting, and no Python installation required. Keep your private keys on the offline signing device.

## 📥 下载与运行 / Download & Run

**[下载比特币离线交易签名工具 V0.8.17](./Bitcoin_Offline_Transaction_Signer.html)**

1. 下载仓库中的 `Bitcoin_Offline_Transaction_Signer.html`。
2. 将文件复制到**可信且已断网**的电脑，使用支持的现代浏览器打开。
3. 通过文件、文本或可用的二维码方式导入在线设备生成的 PSBT。
4. 仔细核对收款地址、发送金额、找零、手续费等信息，再输入匹配的 WIF 私钥签名。
5. 导出已经签名的原始交易 HEX（可保存为 TXT），传回在线设备，由在线钱包或节点核验并广播。

1. Download `Bitcoin_Offline_Transaction_Signer.html` from this repository.
2. Move it to a **trusted, air-gapped computer** and open it in a compatible modern browser.
3. Import a PSBT created on the online device using a file, text, or QR transfer where supported.
4. Verify all transaction details, then provide the corresponding WIF key(s) and sign offline.
5. Export the signed raw transaction HEX (optionally as TXT), transfer it back to an online device, and verify/broadcast it there.

**无需运行 `pip install`、无需 Python、无需部署服务器。 / No Python, pip packages, or server setup required.**

**文件名保持稳定 / Stable filename:** 后续发布新版时，只需用新的 HTML 覆盖仓库根目录中的 `Bitcoin_Offline_Transaction_Signer.html`，无需修改 README 的下载链接；具体版本号仍在页面及本 README 的版本信息中体现。  
For future releases, replace the root `Bitcoin_Offline_Transaction_Signer.html` with the updated HTML; the README download link remains unchanged. The version is displayed inside the app and in this README.

网页底部还提供 **“下载本页面 HTML 到本地”**：下载干净的程序副本，并尽可能保留当前 HTML 文件名；不会把当前填写的私钥、PSBT 或交易结果写入下载文件。  
The footer's **Download this HTML page** action saves a clean program copy using the current HTML filename where possible; it does not embed the current WIF, PSBT, or signed transaction in that copy.

## 🆕 从 Python 版到 HTML 版 / From Python to HTML

本仓库最初发布的是 **Python v0.2.0 手动 UTXO 签名工具**。V0.8.17 已转换为**单文件 HTML + PSBT 工作流**，不应再按照旧版 README 的方式手动输入 TXID、VOUT 和 UTXO 金额进行签名。

This repository originally provided a **Python v0.2.0 signer with manual UTXO entry**. V0.8.17 replaces that workflow with a **self-contained HTML application and PSBT-based signing**. The old manual-input instructions no longer describe the current version.

| 项目 / Item | 原 Python v0.2.0 | 新 HTML V0.8.17 |
|---|---|---|
| 运行 / Runtime | Python 与依赖库 | 单文件 HTML，浏览器打开 |
| 待签交易 / Transaction input | 手动填写 UTXO | 导入 PSBT v0 / 交易 JSON 封装 |
| 私钥 / Private keys | 本地 WIF | 离线设备本地 WIF |
| 核对 / Review | 手动交易参数 | 解析并显示付款、找零、手续费等信息 |
| 签名结果 / Output | Raw transaction HEX | 已签名 Raw HEX / TXT |
| CLTV 时间锁 / Timelocks | 旧版曾提供 | **当前版本不支持** |
| 网络查询与广播 / Network & broadcast | 不支持 | 不支持，交给在线端 |

旧版 Python 代码可作为历史版本留存，但**不建议再把旧版时间锁和手动 UTXO 文档作为新版使用说明**。  
Historical Python code may be kept for reference, but its CLTV/manual-UTXO documentation does **not** apply to the HTML release.

## 🔐 冷热分离工作流 / Online–Offline Workflow

```text
┌──────────────────────────────┐
│ 在线端 / ONLINE              │
│ 查询 UTXO、选择来源与收款信息 │
│ 构建待签名 PSBT              │
└──────────────┬───────────────┘
               │ 仅传输 PSBT / Transfer unsigned PSBT
               ▼
┌──────────────────────────────┐
│ 离线端 / OFFLINE             │
│ 本工具：解析与核对 PSBT      │
│ 输入 WIF，匹配私钥并签名     │
│ 导出已签名交易 HEX          │
└──────────────┬───────────────┘
               │ 仅传输已签名 HEX / Transfer signed HEX
               ▼
┌──────────────────────────────┐
│ 在线端 / ONLINE              │
│ 核验签名交易并广播到目标网络 │
└──────────────────────────────┘
```

**在线端负责构建与广播，离线端只负责核对与签名。** 与本项目配套的使用场景包括 nextBTC Wallet 的观察钱包 PSBT 流程，以及规划中的 **「高级脑在线交易构建工具」**（Bitcoin 主网在线构建端）。

**The online side builds and broadcasts; the offline side reviews and signs.** Compatible project workflows include the watch-only PSBT feature in nextBTC Wallet and the planned **BrainWallet Online Transaction Builder** for Bitcoin mainnet.

## ✅ 主要功能 / Features

- **PSBT v0 导入 / PSBT v0 import**：支持 `.psbt`、`.json`、`.txt` 文件，粘贴 Base64 / JSON，并提供可用的二维码导入方式。
- **直观核对 / Transaction review**：显示收款地址、发送金额、找零地址、找零金额、输入总额与矿工手续费；找零用途无法确认时要求人工核对。
- **本地签名 / Local signing**：匹配一把或多把 WIF 私钥，对支持的标准单签输入签名。
- **地址类型 / Supported single-signature inputs**：Legacy `P2PKH`、Nested SegWit `P2SH-P2WPKH`、Native SegWit `P2WPKH`。
- **结果导出 / Signed output**：查看、复制并下载已签名原始交易 HEX；二维码仅在数据长度与显示条件允许时提供。
- **离线限制 / Offline design**：没有链上查询与广播功能，页面 CSP 禁止网络连接（`connect-src 'none'`）。
- **界面 / Interface**：中英双语、默认暗色主题、可切换明暗、支持手机布局，内置版权信息及下载本页功能。

## 🌐 Bitcoin 与 nextBTC / Network Compatibility

本工具针对采用**兼容 Bitcoin 普通交易、地址、WIF 与 PSBT 签名规则**的场景设计，可配合 Bitcoin 主网和 nextBTC 的相应交易构建工具使用。**签名界面不需要选择网络。**

The signer supports compatible standard signing workflows for Bitcoin mainnet and nextBTC. **There is no network selector in the signing UI.**

> **重要 / Important：** 标准 PSBT 本身并不能可靠证明交易属于哪一条链。签名器不会检查真实链上的 UTXO、余额或交易状态。你必须在在线端确认交易来源及目标网络，并在广播前核对交易；兼容的签名格式也不意味着交易只能在某一条链上有效。
>
> A standard PSBT does not reliably establish the intended blockchain. This tool does not validate live UTXOs, balances, or confirmation state. Verify the origin and destination network with your online builder before broadcasting. Compatible signing formats are not a guarantee of chain-specific replay protection.

## 🚫 当前不支持 / Not Supported

- 自动查询 UTXO、链上余额或确认状态 / Automatic UTXO, balance, or confirmation lookups
- 联网广播交易 / Network broadcasting
- 创建或保管在线钱包 / Online wallet creation or custody
- 多签、Taproot 输入花费 / Multisig or Taproot input spending
- CLTV/P2WSH 时间锁交易签名 / CLTV/P2WSH time-locked spending
- PSBT v2 签名 / PSBT v2 signing
- 对离线设备安全性、链上 UTXO 真实性或未来确认结果作出保证 / Guarantees about device integrity, live UTXOs, or future confirmations

## 🛡️ 安全注意事项 / Security Notes

1. **请真正断网。** 程序本身限制网络连接，不代表联网电脑、浏览器扩展或操作系统已经安全。 / **Use a genuinely air-gapped device.** Application-level restrictions do not secure a compromised computer or browser.
2. **优先使用可信的 PSBT 来源。** 对照独立可信信息核对收款地址、全部输出及费用。 / **Trust but verify the PSBT source.** Independently check destination addresses, outputs, and fees.
3. **不要把 WIF 传给在线设备。** PSBT 与已签名 HEX 可以跨设备传输；私钥不应离开离线环境。 / **Never transfer WIF keys to the online device.** Move PSBT and signed HEX instead.
4. **找零需要特别核对。** 原始交易输出不会自行证明哪笔属于你；必须确认找零地址由自己控制。 / **Verify change ownership.** A transaction output does not prove that you control its address.
5. **注意矿工费。** 错误或恶意 PSBT 可能导致资金损失；本工具的本地安全核查不能替代人工复核。 / **Review fees carefully.** Local checks do not replace independent review.
6. **妥善保存签名结果。** 已签名 HEX 通常可以在之后独立导入在线广播工具，无须重新签名，但交易能否被网络接受仍取决于链上状态。 / **Preserve signed HEX securely.** It may be imported later without re-signing, subject to the network's current state.

**关于内存 / About memory:** 浏览器 JavaScript 运行环境无法像某些原生程序那样保证已用私钥在所有内存副本中被彻底覆写。切勿将“清除输入框”理解为已完成硬件级内存擦除。  
Browser JavaScript cannot guarantee erasure of every in-memory copy of a secret. Clearing the input field is not proof of complete memory sanitization.

## ❓ 常见问题 / FAQ

**Q：为什么不显示二维码？ / Why is the QR code unavailable?**  
**A：** PSBT 或已签名 HEX 可能超出单张二维码的可靠承载范围，请使用文件传输或文本复制。 / The payload may exceed reliable single-QR capacity; use file transfer or text instead.

**Q：可以直接在这个页面广播吗？ / Can this page broadcast?**  
**A：** 不能，也不应该。请将签名后的 HEX 传回联网设备，使用对应网络的钱包或节点广播。 / No. Move signed HEX to the online device and broadcast using the intended network's wallet or node.

**Q：旧 Python 版的时间锁还能用吗？ / Is the old CLTV feature available?**  
**A：** 不属于当前 HTML 版功能。 / No. CLTV signing is outside the current HTML version's scope.

**Q：这是钱包吗？ / Is this a wallet?**  
**A：** 不是。它是配合在线交易构建工具使用的独立离线签名器，不负责查询、管理或广播链上资产。 / No. It is a standalone offline signer, not a blockchain wallet or broadcaster.

## 📦 发布说明 / Release Status

**V0.8.17 · HTML 测试候选版 / HTML test candidate**

已完成网页功能与本地模拟交易流程的测试；**不应把这些测试理解为完整安全审计或 Bitcoin / nextBTC 真实链上资金验收**。建议先使用测试数据及小额交易独立验证，再考虑实际使用。

Browser functionality and locally simulated signing flows have been tested, but **this is not a comprehensive security audit or a claim of completed live-chain validation**. Independently test with synthetic data and small amounts before real-world use.

## 📜 许可证与作者 / License & Author

本项目遵循仓库中的 [MIT License](./LICENSE)。单文件 HTML 所包含的第三方开源组件保留各自的版权和许可证声明。  
This project follows the repository's [MIT License](./LICENSE). Third-party components bundled into the HTML retain their respective copyright notices and licenses.

- **作者 / Author**：达哥 · @btcdage
- **GitHub**：https://github.com/btcdage2000/BrainWalletSigner
- **官方网站 / Website**：https://btcdage.rf.gd/
- **镜像 / Mirror**：https://btcdage2011.github.io/

> **免责声明 / Disclaimer：** 本软件按“原样”提供，不附带任何形式的担保。使用者应理解私钥管理、离线设备安全及数字资产交易的风险，并自行对交易内容和广播结果负责。  
> The software is provided **“AS IS”**, without warranty of any kind. Users are responsible for their keys, devices, transaction review, and network broadcasting decisions.

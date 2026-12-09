# BTC Offline Signer（比特币离线签名工具）
@btcdage

A minimal, air-gapped Bitcoin transaction signer for manual UTXO workflows.
一个极简的、用于手动UTXO流程的比特币离线签名工具。

---

## 🚀 What's New in BrainWalletSigner v0.2.0 (The "Time Capsule" Update)
## 🚀 BrainWalletSigner v0.2.0 新功能（“时间胶囊”更新）

This major update introduces the classic Bitcoin smart contract application—CLTV Absolute Time-lock (BIP-65), along with a complete overhaul of underlying cryptographic memory security and script validation rules. 
本次重大更新引入了比特币原生智能合约的经典应用——CLTV 绝对时间锁（BIP-65），并对底层的密码学内存安全和脚本校验规则进行了全面重构。

### ⏳ 1. New Feature: CLTV Absolute Time-lock (Time Capsule)
### ⏳ 1. 新增功能：CLTV 绝对时间锁（时间胶囊）

*   **Time-lock Address Generation:** Supports offline generation of `P2WSH` time-lock addresses protected by `OP_CHECKLOCKTIMEVERIFY`, using a public key and a specified future time (or block height). 
    **时间锁地址生成：** 支持使用公钥和设定的未来时间（或区块高度），离线生成受 `OP_CHECKLOCKTIMEVERIFY` 保护的 `P2WSH` 时间锁地址。
*   **Delayed Unlocking & Spending:** Natively supports spending time-locked UTXOs during the signing process. By precisely controlling `nSequence` and `nLockTime`, it ensures funds can only be safely extracted after the designated time is reached. 
    **延时解锁花费：** 在签名时原生支持时间锁 UTXO 的花费。通过对 `nSequence` 和 `nLockTime` 的精确控制，确保资金在设定的时间到达后方可安全提取。
*   **Visual DateTime Picker:** Built-in visual date and time selector that automatically converts between real-world time, UTC, Unix timestamps, and block heights. 
    **可视化日期时间组件：** 内置可视化的时间选择器，自动进行现实时间、UTC 时间与 Unix 时间戳或区块高度的无缝换算。
*   **Automatic Offline Backup:** When generating a time-lock address, a `.txt` backup file containing the `Redeem Script` is automatically saved in the program's directory, preventing permanent fund lockup due to lost scripts. 
    **自动脱机备份：** 生成时间锁地址时，会在程序同目录下自动生成包含 `Redeem Script (赎回脚本)` 的 `.txt` 备份文件，防止用户因遗失脚本导致资产永久锁死。

### 🛡️ 2. Industrial-grade Security Enhancements
### 🛡️ 2. 工业级安全加固

*   **Memory Scrubbing:** Integrates low-level `ctypes` operations. After signing is complete, private keys in memory are instantly and manually overwritten with zeros (`0x00`), effectively mitigating memory dump or scraping attacks in offline environments. 
    **内存碎纸机：** 引入 `ctypes` 底层操作。在完成签名后，私钥将在内存中被瞬间手动覆写清零（`0x00`），有效抵御离线环境下的内存 Dump 或碎片提取攻击。
*   **Anti-Blind-Signing & Strict Script Validation:** Strictly parses user-input `Redeem Scripts`. During the low-level signing process, it forcibly compares the "public key within the script" against the "private key provided by the user", intercepting immediately if they don't match. This completely eliminates the risk of hackers using malicious scripts for "phishing blind signatures". 
    **防盲签与脚本强校验：** 严格解析用户输入的 `Redeem Script`。在签名底层强制比对“脚本内的公钥”与“用户输入的私钥”，若不匹配立即拦截，彻底杜绝黑客利用恶意脚本进行“钓鱼盲签”的风险。
*   **Anti-Change-Trap:** Forcibly verifies that the "receiving address" and "change address" cannot be the same. Integrates strict Bech32 checksum validation; a single incorrect character will trigger a safety interception to prevent funds from being sent to a black hole. 
    **防找零陷阱：** 强制校验“接收地址”与“找零地址”不能相同；集成严格的 Bech32 Checksum 校验，输错任何一个字符均会安全拦截，防止资产打入黑洞。
*   **Precise Miner Fee Estimation:** Abolishes rough heuristic estimates. It strictly calculates the weight/volume of `Legacy (148vB)`, `P2WPKH (68vB)`, and `P2WSH-CLTV (112vB)` according to the Bitcoin protocol, ensuring miner fees (`sat/vB`) are flawlessly accurate to prevent stuck transactions. 
    **精准矿工费估算：** 废除经验估算值，严格按照比特币协议分别计算 `Legacy (148vB)`、`P2WPKH (68vB)` 与 `P2WSH-CLTV (112vB)` 的权重体积，确保矿工费（sat/vB）精确无误，防止交易卡死。

### 💻 3. Geek-level UI / UX Upgrades
### 💻 3. 极客级 UI / UX 升级

*   **Dual-Tab Layout:** Adopts a clean tabbed interface, perfectly separating [Address Generation] from[Offline Signing] for a more professional and uncluttered look. 
    **双页选项卡 (Tabs)：** 采用清晰的分页布局，将【地址生成】与【离线签名】完美分离，界面更加清爽专业。
*   **Anti-Footgun Receipt:** Before generating the raw hex signature, a final confirmation checklist is forcibly popped up, detailing "fund origin tracking, amount sent, change, miner fee, and transaction size." 
    **防误操作总账单：** 在生成十六进制签名（Raw Hex）前，强制弹出包含“资金归属追踪、转出、找零、手续费、体积”的最终确认清单。
*   **Transaction Details Ticket:** Upon successful signing, a standalone window with a QR code and transaction receipt pops up, supporting one-click copying of the Hex code. 
    **交易详情小票：** 签名成功后，弹出独立的二维码与交易回执窗口，支持一键复制 Hex 代码。
*   **One-Click Zeroing for Standard Transfers:** Supports a one-click reset of the `TX Locktime` to 0, ensuring standard transactions (P2PKH/P2WPKH) take effect immediately. 
    **普通转账一键归零：** 支持一键将 `TX Locktime` 重置为 0，确保普通交易（P2PKH/P2WPKH）立即生效。

### ⚠️ Important Notices for v0.2.0
### ⚠️ v0.2.0 重要提示

1.  **Redeem Script is Life:** For time-locked addresses, you must possess BOTH the [Private Key] AND the [Redeem Script] to unlock the funds. Please keep the generated script physically safe offline. 
    **赎回脚本即生命：** 对于时间锁地址，必须同时拥有【私钥】+【Redeem Script】才能解锁资金。请务必妥善物理保管生成的脚本。
2.  **MTP Delay Mechanism:** When executing a time-lock unlock, the Bitcoin network follows the **MTP (Median Time Past of the last 11 blocks)** consensus. This time is typically **about 1 hour slower** than real-world time. If the real-world time has passed but broadcasting prompts `non-final (code -26)`, please be patient and wait for the network to mine more blocks. 
    **MTP 延迟机制：** 在执行时间锁解锁时，比特币网络遵循 **MTP (过去11个区块时间中位数)** 共识。该时间通常比现实时间**慢约 1 小时**。若现实时间已到但广播提示 `non-final (code -26)`，请耐心等待网络出块。

# ⚠️ SECURITY MODEL（安全模型）

**EN**

This tool is designed **ONLY** for:

* Fully offline (air-gapped) environments
* Manual UTXO input from trusted sources

The author is **NOT responsible** for:

* Incorrect UTXO amounts
* Wrong recipient or change addresses
* Compromised or non-secure environments
* Any loss of funds due to misuse

---

**中文**

本工具**仅适用于**：

* 完全离线（Air-gapped）环境
* 从可信来源手动输入 UTXO 数据

作者**不对以下情况负责**：

* UTXO 金额填写错误
* 接收地址或找零地址错误
* 运行环境被入侵或不安全
* 因误用导致的任何资产损失

---

# 📌 DESIGN PRINCIPLE（设计原则）

**EN**

This is NOT a wallet.

This tool intentionally:

* Does NOT connect to the internet
* Does NOT fetch blockchain data
* Does NOT verify UTXOs
* Does NOT use PSBT

It is a **manual, deterministic signing tool**.

---

**中文**

这不是一个钱包。

本工具刻意：

* 不联网
* 不获取链上数据
* 不验证 UTXO
* 不使用 PSBT

它是一个**完全手动、确定性的签名工具**。

---

# ✅ SUPPORTED FEATURES（支持功能）

* Single-signature transactions（单签交易）
* P2PKH（1开头地址）
* P2WPKH（bc1q 开头地址）
* Manual UTXO input（手动输入UTXO）
* Fee calculation (rate or fixed)（手续费计算：费率/固定）
* Change output handling（找零处理）
* Dust protection（粉尘保护）
* QR code export（二维码导出）
* Bilingual UI（中英双语界面）

---

# ❌ NOT SUPPORTED（不支持）

* Multi-signature（多签）
* Taproot spending（Taproot 花费）
* PSBT workflow
* Hardware wallet integration
* Automatic UTXO discovery
* Network broadcasting

⚠️ Note:
Sending **to** Taproot (bc1p) addresses is allowed, but spending from them is NOT supported.

---

# ⚠️ IMPORTANT WARNINGS（重要警告）

## 1. UTXO AMOUNT MUST BE 100% ACCURATE

UTXO 金额必须 100% 准确

If the input amount is incorrect:

* The transaction will be invalid
* Or the fee will be unintentionally increased

---

## 2. THIS TOOL DOES NOT VERIFY ANYTHING

本工具不会验证任何链上数据

You are responsible for:

* TXID correctness
* VOUT correctness
* Amount correctness

---

## 3. FEE IS ESTIMATED ONLY

手续费仅为估算

* Fee rate mode is approximate
* Final fee depends on actual transaction size

---

## 4. HIGH FEE PROTECTION EXISTS

存在高手续费保护机制

* Warning for unusually high fee
* Hard rejection for extreme fee

---

## 5. DUST HANDLING

粉尘处理

* Change < 546 sats will be merged into fee automatically

---

# 🧠 RECOMMENDED WORKFLOW: COLD-HOT SEPARATION
# 推荐工作流：冷热分离架构

**EN**

For maximum security, use this tool in conjunction with the [Brain Wallet Generator](https://github.com/btcdage2000/BrainWalletGenerator) by @btcdage.

1.  **Generation (Offline):** Use the *Brain Wallet Generator* on an air-gapped PC to create high-entropy keys (WIF). Save your addresses and keep the WIF secret.
2.  **Deposit (Online):** Send funds to your generated address from an exchange or hot wallet.
3.  **Inquiry (Online):** Use a block explorer (e.g., mempool.space) to find your **TXID**, **VOUT**, and **Amount**.
4.  **Signing (Offline):** Use this *BTC Offline Signer* to sign the transaction. Input the WIF and UTXO data manually.
5.  **Broadcasting (Online):** Scan the generated QR code or copy the Raw Hex to an online device and broadcast it via a full node or web service.

---

**中文**

为了实现最高级别的安全性，建议配合 @btcdage 开发的 [高级脑钱包生成器](https://github.com/btcdage2000/BrainWalletGenerator) 使用，构建完整的“冷热分离”方案：

1.  **生成（离线）：** 在断网电脑上使用“脑钱包工具”生成高熵私钥（WIF）。记录地址，严密保管私钥。
2.  **注入（在线）：** 从交易所或热钱包向你的离线地址转入 BTC。
3.  **查询（在线）：** 通过区块浏览器（如 mempool.space）查询该地址的 **TXID**、**VOUT索引** 和 **准确金额**。
4.  **签名（离线）：** 在断网电脑上打开本“离线签名工具”，手动录入上述数据和私钥进行签名。
5.  **广播（在线）：** 扫描生成的二维码或复制十六进制（Raw Hex），在联网设备上通过全节点或区块浏览器发布交易。

> 💡 **Tip:** This combination eliminates the need for expensive hardware wallets while maintaining physical isolation.
> **提示：** 这种“双剑合璧”的方案在保持物理隔离的同时，完全省去了购买昂贵硬件钱包的必要。


# 🧪 HOW TO USE（使用方法）

**EN**

1. Run on an offline computer
2. Input UTXO (TXID / VOUT / Amount / WIF)
3. Enter recipient address and amount
4. Set fee
5. Click "Verify & Sign"
6. Confirm details
7. Export raw transaction or QR

---

**中文**

1. 在离线电脑运行
2. 输入 UTXO（TXID / VOUT / 金额 / 私钥）
3. 输入接收地址和金额
4. 设置手续费
5. 点击“验证并签署交易”
6. 确认信息
7. 导出交易或二维码

---

# ⚠️ KNOWN LIMITATIONS（已知限制）

* No UTXO validation
* No protection against clipboard/address replacement attacks
* No recovery mechanism for mistakes
* No transaction preview beyond summary
* Fee estimation is not exact

---

# 🧠 INTENDED USERS（目标用户）

This tool is intended for:

* Advanced users
* Developers
* Air-gapped workflows
* Educational purposes

Not recommended for beginners.

---

本工具适用于：

* 有经验的用户
* 开发者
* 离线签名场景
* 教学用途

不建议新手使用。

---

# 📜 DISCLAIMER（免责声明）

**USE AT YOUR OWN RISK.**

This software is provided "as is", without warranty of any kind.

---

**使用本工具即表示你已理解并接受所有风险。**

本软件不提供任何形式的担保。

---

# 👤 Author

BTC DAGE (@BTCDAGE)

---

# ⭐ FINAL NOTE（最后说明）

This tool prioritizes:

> Simplicity > Automation
> Determinism > Convenience
> Offline Safety > Feature Completeness

---

本工具优先考虑：

> 简单性 > 自动化
> 确定性 > 便利性
> 离线安全 > 功能完整性

---

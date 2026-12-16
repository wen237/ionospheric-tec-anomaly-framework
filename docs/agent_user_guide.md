# Scientific AI Agent — Beginner User Guide / 初學者操作手冊

**版本範圍：MVP-04（2026-12-08 已驗證的工作流程）**  
**平台：Windows 11 + PowerShell + Python 3.10+**  
**適用案例：Afghanistan 2022、Tohoku 2011；公開 Repository 不含原始科學資料。**

本手冊從零開始說明如何安裝、理解、離線操作、準備真實科學證據，以及閱讀 Agent 的結果。**第一次接觸專案的使用者，請先完成第 1–4 節，不必持有 API Key 或原始 GIM 資料。** 需要真實資料或付費 API 的步驟明確標記為「進階／需研究者授權」。

The guide is intentionally workflow-first. The safe synthetic example is not real earthquake evidence, and the verified live run is not an automatically repeatable public command.

## 0. 先理解你正在使用什麼

| 元件 | 功能 | 是否由 LLM 自行執行 |
| --- | --- | --- |
| Framework A | TEC 時序／四分位異常偵測 | 否；使用事先執行並驗證的結果 |
| Framework B | 歷史 One-Proportion Z-Test | 否 |
| Framework C | K-Means 與歷史候選時間錨點 | 否 |
| Framework D | 全球格點的空間異常比例／圖 | 否 |
| EvidenceTools | 唯讀讀取保存的科學結果 | LLM 可選擇呼叫 |
| Fact Registry | 將回傳欄位映射成可核對 Fact ID | Python 控制 |
| LLM Scientific Agent | 選擇檢索工具、整合證據、撰寫 Assessment Draft | 是 |
| Python Validator | 驗證來源、數值、極性、群集、單位、範圍與授權 | 否 |
| Human Researcher | 審查科學推論、採納／拒絕結論、決定後續實驗 | 人工決定 |

**設計原則：Hard Validation for Evidence, Soft Review for Scientific Interpretation, Human Authority for Scientific Decisions.**

`ready_for_human_review` 表示 **技術性 Evidence Validation 通過**，**不等於**地震因果關係已驗證、前兆已科學接受或新實驗已獲授權。

### 0.1 AI Agent 不等於 LLM，也不等於所有 Python 程式

本專案中的 **Scientific AI Agent** 是 **LLM + Python Agent Controller + 可呼叫的 EvidenceTools + 驗證／狀態管理** 共同組成的軟體系統；它並非「人和 LLM 以外所有程式的總稱」。Scientific Frameworks A+B+C+D 是研究方法及其實作，與 Agent 協作，但現有 Agent **沒有**執行這些 Framework 的自主工具權限。研究者是整個科學工作流程的目標設定者、審核者與科學決策者。

這份區分可用一個具體例子理解：LLM 產生 `get_historical_context` 的工具呼叫，Python Controller 核對請求後呼叫 `EvidenceTools.call()`；EvidenceTools 讀取事先計算並保存的 Z-Test／K-Means 摘要，傳回原始證據與來源資訊。**這次工具呼叫不會重新執行 Z-Test 或 K-Means。** LLM 再依據查詢結果決定是否需要下一項證據。

| 角色 | 目前程式／功能 | 誰負責什麼 |
| --- | --- | --- |
| Human Researcher | 研究者與獨立人工執行流程 | 提供研究問題、審核資料與研究參數、核准時間窗口、另行執行 D、評估科學結論 |
| LLM | GPT-6 Astra（已驗證的 Live Backend） | 在允許範圍內決定下一個唯讀 Tool、其參數，整合證據並撰寫 Draft；**不直接執行 Python** |
| Agent Controller / Orchestrator | `src/agent/scientific_review_agent.py`、`src/agent/reviewable_assessment.py` | 管理模型請求、工具循環、階段、次數限制、Draft 保存、失敗與最終狀態 |
| Scientific Evidence Tools | `src/agent/scientific_evidence_tools.py` | 按工具介面檢索**已保存且經綁定**的科學輸出，返回可追溯證據；不重算 A/B/C/D |
| Fact Registry / Python Validator | `src/agent/fact_registry.py`、`src/agent/scientific_semantics.py` 等 | 確定性檢查引用、數值、資料來源、極性、群集、單位、窗口與科學角色；不判斷因果機制真偽 |
| Scientific Frameworks | `src/temporal_anomaly/`、`src/statistical_clustering/`、`src/spatial_verification/` | 在**另外授權的研究工作流程**中執行時序、統計、分群和空間科學計算 |

同樣是 Python，可能負責三種不同任務：**Scientific Computation**（例如執行 K-Means）、**Agent Orchestration**（根據模型選擇轉交工具與管理回合），以及 **Deterministic Validation**（核對 Fact IDs 與數值）。程式語言相同，不代表它們具有相同的角色或自主性。

### 0.2 目前真正的 Tool-Calling Agent Loop

```text
Human researcher: research question + reviewed data/authority boundary
    |
    v
Python Agent Controller -> LLM: question + permitted tool schemas + context
    |                                     |
    |                  LLM selects a tool and arguments
    |<------------------------------------|
    v
Python validates the call -> EvidenceTools.call(tool, arguments)
    |
    v
Read a validated, saved scientific evidence view + source / Fact ID
    |
    v
Python sends tool result back to LLM
    |
    +---- LLM may select another permitted evidence tool (bounded loop)
    |
    v
LLM submits Assessment Draft
    |
    v
Python saves original Draft BEFORE deterministic validation
    |
    +---- factual/structural engineering issues: bounded revision if permitted
    |
    v
ready_for_human_review (only when technically validated)
    |
    v
Human researcher independently judges interpretation and next experiments
```

**自主性存在於每次循環中的工具選擇、查詢參數及證據整合**；Python 負責實際執行工具、強制權限與保存結果。模型不能靠文字要求繞過 Controller 的工具限制，也沒有模型控制的 Framework D 執行工具。

在 `reviewable_assessment.py` 中，`model.respond(...)` 取得 LLM 的工具要求，`evidence.call(...)` 執行被允許的唯讀查詢；進入 Draft 階段後 Controller 不再提供 Evidence Retrieval Tools。Draft 通過硬性驗證後由 Python Finalize，狀態轉為 `ready_for_human_review`，**不是** `scientific_approval=true`。

### 0.3 Scientific Workflow 與 Agent Loop 是不同層次

**Pre-Spatial 與 Post-Spatial 是兩次可以彼此獨立的 Agent Evaluation**，而非同一段 LLM 對話的前後半段。兩者在整體研究流程中藉由已保存的 Evidence、來源 Hash、Selection Record 與研究者決策互相銜接。

```text
[Researcher-approved data and scientific settings]
                       |
[Framework A + B + C executed / evidence saved]
                       |
            Pre-Spatial Agent Loop
             (read-only tools + LLM)
                       |
           [Human Review / window decision]
                       |
    [Researcher separately authorizes and runs D]
                       |
     [D results validated and stored as evidence]
                       |
            Post-Spatial Agent Loop
        (A+B+C+D, EPZ/weather as available)
                       |
             [Human Scientific Review]
```

- **Pre-Spatial Agent**：分析已保存的 A、B+C、候選窗口與可用天氣資料；可建議後續空間驗證，但不能決定已核准窗口或自行執行 D。
- **Human Handoff**：研究者查看建議、保留或修改窗口，並**另行**決定是否進行 Framework D。
- **Post-Spatial Agent**：在 D 已經執行與保存後，綜合 A+B+C+D、EPZ 與太空天氣（實際可用哪些 Tools 取決於綁定與模式），產生可供人工審查的 Assessment。
- **Human Scientific Review**：獨立判斷證據是否符合發表方法的科學接受準則；技術驗證通過不等於確認地震前兆、物理歸因或預測能力。

這個架構稱為 **Bounded, Evidence-Driven, Human-Governed Scientific AI Agent** 更貼近現況。**2026-12-08 的驗證是單次新 Post-Spatial Live Agent Run 的 Evidence-to-Assessment 成功，不是原始 GIM 到結論的全自動研究流程，也不是 Pre→D→Post 全部在單次 LLM 執行中完成。**

### 0.4 Agent 的自主能力、Tools、Frameworks 與 Skills

| 行為 | 現在誰可以做 |
| --- | --- |
| LLM 自主選擇已授權唯讀工具與查詢參數 | **可以**；Python 強制驗證範圍與次數 |
| 根據前一個結果選擇下一個證據工具 | **可以**，在有界 Tool Loop 內 |
| 整合 Framework 證據、提出解釋與後續實驗建議 | **可以**，但只是未經科學驗證的建議 |
| 自動修改科學參數、重新執行 A+B+C+D | **不可以**；需要另外核准的工作流程 |
| 自動批准窗口、實驗或地震因果結論 | **不可以**；研究者負責 |
| 依標準化 Skill 定義動態載入完整 TEC SOP | **目前未實作為 Agent Skill 系統**；指南與工作流程文件不是可調用的 Skill |

**Framework** 是科學演算法／計算模組，例如 Z-Test；**Tool** 是 Agent 可呼叫的操作，例如 `get_historical_context()`（目前是讀取保存結果）；**Skill** 通常是一組可重複使用的任務指示、步驟和相關資源，並非成為 Agent 的必要條件；**Workflow** 則是 Pre → Human → D → Post → Human 的整體研究流程。這些名稱不能互換。

目前 MVP 的研究問題是：**在可信來源、可追溯證據與確定性檢查下，LLM 能否自主檢索與整合已執行的科學結果，提出可供研究者判斷的 Assessment？** 它不是能自行發起和完成全套科學實驗的 Autonomous Scientist。

### 兩種主要研究模式

1. **Pre-Spatial**：查看 Framework A、B+C、候選窗口與可用太空天氣資料，提出供研究者審查的窗口或後續分析建議；不能自行執行 D。
2. **Post-Spatial**：研究者已另行執行並核准 Framework D 結果後，Agent 讀取已保存的空間／EPZ 診斷，整合正反證據並提供 Human Review Assessment。

**典型流程**：案例與資料 → Python Framework 產生已保存科學結果 → 綁定與檢查 Evidence → LLM 逐次查詢唯讀 Tools → Draft → Hard Validation → `ready_for_human_review` → 研究者科學審查。

## 1. Windows 環境安裝（不需 API Key）

安裝 Git 與 Python 3.10 或以上版本，開啟 **PowerShell**。下列範例假設 Git 已安裝：

```powershell
git clone https://github.com/wen237/ionospheric-tec-anomaly-framework.git
cd ionospheric-tec-anomaly-framework
git status
python --version

python -m venv .venv
.\.venv\Scripts\python.exe -m pip install --upgrade pip
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
```

如要執行另行授權的 OpenAI Live API，才需要選擇性安裝：

```powershell
.\.venv\Scripts\python.exe -m pip install -r requirements-agent.txt
```

`cartopy` 為部分地圖繪製功能的選用依賴；單純測試 CLI 或離線 Synthetic Demo 不必先安裝。依賴清單不是精確鎖版環境；若要發表可重現實驗，請另存版本紀錄。

檢查程式入口：

```powershell
.\.venv\Scripts\python.exe -B -m examples.run_scientific_case_agent --help
.\.venv\Scripts\python.exe -B -m examples.scientific_case_workflow --help
.\.venv\Scripts\python.exe -B -m examples.scientific_case_workflow case-info --case config/cases/tohoku_2011.json
```

`case-info` 只顯示案例設定，不會執行科學 Framework 或呼叫 LLM。

## 2. 先驗證安裝：離線測試

```powershell
.\.venv\Scripts\python.exe -B -m pytest tests/agent/test_reviewable_assessment.py tests/agent/test_timeout_recovery.py -q -p no:cacheprovider
```

也可進行較廣泛的離線測試：

```powershell
.\.venv\Scripts\python.exe -B -m pytest tests -q -p no:cacheprovider
```

部分測試依賴未發布的歷史資料、原論文 mask 或選用工具，可能 Skip。應以自己實際的 passed／skipped／failed 紀錄為準，不能直接套用其他機器的測試數字。

## 3. 第一次操作：不需要科學資料的 Synthetic Demo

**建議第一個親手完成的範例。** 它使用人造測試資料與 `FakeModel`，檢查資料／工具／Agent 介面是否接得起來；它不是 OpenAI LLM 的真實推理，也不是 Tohoku 的實測結果。

```powershell
.\.venv\Scripts\python.exe -B -m examples.demonstrate_case_generalization `
  --case tohoku_2011 `
  --output-dir outputs\tutorial_synthetic_tohoku_01
```

完成後可觀察：

```powershell
Get-ChildItem .\outputs\tutorial_synthetic_tohoku_01 -Recurse -File |
  Select-Object FullName, Length
```

此命令會建立本機 `outputs/` 檔案；再次執行時請換用**全新**目錄，例如 `tutorial_synthetic_tohoku_02`，不要覆蓋先前結果。

再做一次 Afghanistan 的合成流程，觀察相同 Agent 介面如何接入不同案例：

```powershell
.\.venv\Scripts\python.exe -B -m examples.demonstrate_case_generalization `
  --case afghanistan_2022 `
  --output-dir outputs\tutorial_synthetic_afghanistan_01
```

**學習檢查點**：你應能指出「科學數值由誰產生」、「LLM 工具調用由誰控制」、「Human Review 由誰做」，以及為何 Synthetic 成功不能推導出真實地震研究結論。

## 4. 使用案例與 CLI 導航

| 用途 | 實際入口 |
| --- | --- |
| 案例資訊、資料檢查、時序／歷史輸入準備 | `examples.scientific_case_workflow` |
| 共享 Scientific Agent CLI（推薦入口） | `examples.run_scientific_case_agent` |
| 舊名稱但相同的 Agent CLI 實作 | `examples.run_afghanistan_mvp_agent` |
| 合成案例整合展示 | `examples.demonstrate_case_generalization` |
| 經研究者核准之 Post-Spatial 保存證據整合 | `examples.prepare_post_spatial_evidence` |
| 舊 Framework／Stage 2 API 與 CLI | [framework_reference.md](framework_reference.md) |

`examples.run_scientific_case_agent` 是非常薄的入口，實際委派給 `examples.run_afghanistan_mvp_agent.main`。因此**不能因舊檔名帶有 Afghanistan 就以為 Agent 只支援此案例**。

查看子命令：

```powershell
.\.venv\Scripts\python.exe -B -m examples.scientific_case_workflow preflight --help
.\.venv\Scripts\python.exe -B -m examples.scientific_case_workflow prepare-temporal --help
.\.venv\Scripts\python.exe -B -m examples.scientific_case_workflow historical-bc --help
.\.venv\Scripts\python.exe -B -m examples.scientific_case_workflow assemble-pre-spatial --help
```

## 5. 真實科學資料準備：進階、需原始資料與研究者核准

公開 GitHub **沒有**提供原始 CODE GIM/IONEX、歷史 TEC、地震目錄、本機選定窗口、Space Weather 原始輸出或驗證後的完整 Evidence Bundle。僅有 `config/cases/*.json` **不能直接產生真實科學結論或開始 Live Evaluation**。

在你的機器上，分別準備並核對：

- 已知來源及 UTC 定義的 GIM 日檔（A/D 必須遵守其案例原生時間解析度）。
- Framework A 所需的時序窗口與前 15 日參照期。
- B+C 所需的原始歷史 TEC 與對應地震目錄（不可自動用不同資料源替換）。
- 太空天氣 Kp、Dst、F10.7 保存資料與其時間解析度／來源。
- 若進入 Post-Spatial：研究者核准的窗口、**已執行**的 D 空間結果與驗證紀錄。
- 由 Host/研究者檢查的 Manifest Binding、Hash、Size、Case/Selection 身分資訊。

**依賴順序（非一鍵自動流程）**：

```text
Original GIM / historical TEC / catalog / weather data
        |
        +--> scientific_case_workflow preflight
        +--> scientific_case_workflow prepare-temporal  (Framework A evidence)
        +--> scientific_case_workflow historical-bc     (Framework B+C context)
        |
        +--> scientific_case_workflow assemble-pre-spatial
                      |
                      v
               Pre-Spatial evidence
                      |
          [Researcher reviews/selects window]
                      |
           [Researcher separately executes D]
                      |
       [Verify saved D result and source hashes]
                      |
           prepare_post_spatial_evidence
                      |
                      v
               Post-Spatial evidence
```

例如先了解 Tohoku 的輸入要求（只讀）：

```powershell
.\.venv\Scripts\python.exe -B -m examples.scientific_case_workflow case-info `
  --case config/cases/tohoku_2011.json
```

資料準備命令的參數要與你已核對的本機路徑、原始輸入及研究者批准選擇一致。**不要直接複製歷史實驗 Runbook 的本機絕對路徑、雜湊或已使用 Launcher，當作新一次執行的授權。**

真實流程進一步參考 [HITL MVP Guide](e2e_hitl_mvp.md)、[Framework Reference](framework_reference.md)、[MVP-04 Closeout](mvp04_closeout.md)。

## 6. 讀取已保存的 Evidence，啟動 Pre-/Post-Spatial Agent

### 6.1 必備參數的意義

| 參數 | 意義 |
| --- | --- |
| `--mode pre_spatial\|post_spatial` | 決定可查詢的科學證據與工具 |
| `--case` | 科學案例 JSON 或支援的案例 ID |
| `--evidence-root` | 本機已保存 Evidence Bundle 的根目錄 |
| `--case-bundle-binding` | Host 已核對的 Manifest JSON（身分／SHA-256／Size） |
| `--reasoning-bindings` | 選用的太空天氣／敏感度等證據來源綁定 |
| `--output-dir` | 必須不存在的全新輸出目錄 |
| `--polarity-aligned` | 啟用已核准極性／觀測角色一致性檢查 |
| `--reviewable-assessment` | 保存 Draft、進行有界修訂，交付 Human Review |
| `--citation-protocol fact_registry_v1` | 使用可追溯 Fact IDs |
| `--fake-script` | 模擬模型工具序列；不是 LLM |
| `--model ... --live` | Real execution on the selected provider; legacy default is OpenAI; separate authorization required |


### Local Ollama backend (LLM-01C integration)

The shared CLI preserves OpenAI and FakeModel. Choose
`--backend ollama --live --model qwen3:14b` explicitly for local Ollama,
`--backend openai --live --model <approved-model>` for OpenAI, or
`--backend fake --fake-script <script.json>` for scripted offline calls.
Without `--backend`, existing `--live` selects OpenAI and `--fake-script`
selects FakeModel. The older OpenAI API paragraph below describes that legacy
cloud path; `--live` now means real execution using the selected provider.
Selection fragments still require the existing evidence/output arguments.

Ollama is loopback-only, requires Fact Registry V1 and an explicit installed
model, and never starts a service, installs/downloads a model or falls back to
OpenAI. Ollama-specific options include `--ollama-endpoint`,
`--ollama-num-ctx`, `--ollama-num-predict`, `--ollama-timeout-seconds`,
`--ollama-model-digest` and `--ollama-runtime-version`. Identity options
are declarations, not independent verification. OpenAI model profiles cannot
be combined with Ollama. Live use needs separate researcher authorization.

Ordinary CLI defaults are 8192 context / 256 output / 180 seconds; these fail
closed before transport for full Agent schemas. The dedicated approved synthetic
pilot instead used 40960 context / 8192 output / 180 seconds, two retrievals,
one revision and four requests, with thinking/streaming disabled and no retries.
That fixed guarded workflow is not an unrestricted CLI or scientific evaluation.
Do not substitute the 65536-context mocked test setting as a verified live limit.

The one successful Qwen3 14B Q4_K_M pilot used fabricated evidence and Fact
Registry numerical-binding feedback: Draft 00 remained rejected, Draft 01
validated, and final status was `ready_for_human_review`. It granted neither
scientific approval nor execution eligibility and does not establish repeated
reliability. Saved runs can be inspected using the
[Replay GUI](replay_gui.md) and exported as separate
[Human Review annotations](human_review_gui.md); synthetic annotations remain
training-only. See [current limits, measured resources and final offline
verification](../README.md#local-ollama-integration-status-llm-01c).

### 6.2 CLI 參數範本（**不可直接執行**）

先在第 3 節完成 Synthetic Demo。若已建立且獨立核對真實 Evidence Binding，才能填寫以下佔位路徑。

```powershell
.\.venv\Scripts\python.exe -B -m examples.run_scientific_case_agent `
  --mode post_spatial `
  --case config/cases/tohoku_2011.json `
  --evidence-root "<VERIFIED_EVIDENCE_ROOT>" `
  --case-bundle-binding "<VERIFIED_MANIFEST_BINDING_JSON>" `
  --reasoning-bindings "<VERIFIED_REASONING_BINDINGS_JSON>" `
  --output-dir "<FRESH_OUTPUT_DIRECTORY>" `
  --polarity-aligned `
  --reviewable-assessment `
  --citation-protocol fact_registry_v1 `
  --fake-script "<VALID_SCRIPTED_MODEL_CALLS_JSON>"
```

這段範本需自行提供有效的 Script 與 Evidence。**不是**第 3 節 Synthetic Demo 的直接替代品，也**不是** 2026-12-08 真實 Astra 運行的精確指令。

Pre-Spatial 的 `--mode` 改為 `pre_spatial`，並使用相對應的真實 Pre-Spatial Bundle、Binding、研究問題；沒有相關綁定的工具不會憑空出現。

真實 API 路徑會使用 `--model <RESEARCHER_APPROVED_MODEL> --live`，而不是 `--fake-script`。需先確認費用／證據分享範圍和新執行授權；**不應**把 API Key 寫入 JSON、Shell Script、Git 或報告。現有公開 CLI 的 Astra High Profile 不等於 2026-12-08 私有 Launcher 的 600 秒 Timeout 設定；後者使用獨立、經雜湊固定的本機 Runner。勿推測現有 CLI 具有 `--timeout 600` 參數。

**重要**：公開 Framework/Agent 代碼保留執行界線；舊成功或失敗的單次 Launcher 均不可重用。模型選擇工具、執行結果與研究者接受彼此獨立。

## 7. 模型與執行模式要分清楚

| 模式 | 是否使用真實 LLM | 是否需要真實地震資料 | 主要用途 |
| --- | --- | --- | --- |
| Synthetic integration | 否，使用 FakeModel | 否 | 學習架構、測試介面 |
| Scripted FakeModel + Saved Evidence | 否 | 視 Evidence 而定 | 確定性離線控制器／驗證測試 |
| OpenAI Live + Saved Evidence | 是 | 必須有已核對的真實 Evidence | 有界 Tool Calling 與 Assessment |
| Saved live Trace review | 不再呼叫模型 | 已保存的輸出檔 | 審閱／展示已發生的真實執行 |
| Local Ollama | Yes, with explicit `--backend ollama --live --model qwen3:14b` | Separately approved evidence and runtime preparation | Bounded local native Tool Calling; no fallback or scientific authority |

軟體的 `max_requests` 或 `max_retries=0` 並不是費用限制。外部 API 運行前需確認 API Project 預算；不要在沒有使用者授權的情況下執行付費流程。

## 8. 如何解讀輸出與 Human Review

`ready_for_human_review` **只代表工程層面可送交人工科學審查**。請將模型所說的「observed facts」和「scientific interpretations」分開閱讀。

| 輸出 | 應查看什麼 |
| --- | --- |
| `agent_trace.json` | 每一步的 `phase`、`offered_tools`、實際工具呼叫、回傳證據與 token 使用量 |
| `draft_00.arguments.txt` | 模型原始 Draft；寫入在 Python 驗證之前 |
| `draft_00.validation.json` | `validated`、`validation_issues` |
| `scientific_assessment.json` | 機器可讀的觀測事實、證據引用、科學推論、假說、限制與建議 |
| `scientific_assessment.md` | 人工審查版本（可能含 JSON／Fact IDs，非排版完成的論文） |
| `draft_state.json` | 已查詢的 Evidence、Fact Catalogs、Draft 進度與狀態 |
| `run_record.json` | 模型、限制、結果、來源身分、Finalization 與 STOP 原因 |
| `adapter_error.json` | 可能的 SDK/模型適配層錯誤；不存在不一定代表有錯 |
| `*.process_outcome.json` | **僅特定受控 Launcher 會有**，可獨立確認完整 Live Workflow 是否通過 |

安全的 PowerShell 讀檔方式（請改成你自己**已存在**的 Run Directory）：

```powershell
$run = "<EXISTING_RUN_DIRECTORY>"
Get-Content (Join-Path $run "run_record.json") -Raw |
  ConvertFrom-Json |
  Select-Object status, stop_reason, model_requests, final_assessment_submissions, scientific_approval

Get-Content (Join-Path $run "draft_00.validation.json") -Raw | ConvertFrom-Json
Get-Content (Join-Path $run "scientific_assessment.md") -TotalCount 45
```

Human Review 的最小檢查順序：

1. 確認案例、來源與研究者所選窗口沒有被更換。
2. 確認 `run_record` 的結束狀態，以及 Draft Validation 的可重現結果。
3. 按照 Fact IDs 核對主要觀測值、極性與空間範圍。
4. 檢查 Alternative Explanations：例如 Kp/Dst/F10.7、資料品質、EPZ 幾何與時間解析度。
5. 將「可以支持的科學判斷」、「未證實的假說」與「缺少的證據」個別記錄。
6. **由研究者本人**決定接受、修改、保留或拒絕科學解讀；此決定不會因 `validated=true` 自動發生。

不要把 `process_exit_code=0` 當作科學成功；也不要將 `scientific_approval=false` 解讀為技術失敗。

## 9. 常見錯誤與處理

| 現象 | 優先檢查／處理 |
| --- | --- |
| `python` 或 `git` 找不到 | 確認 Git/Python 安裝與 PATH；使用 `.venv\Scripts\python.exe` |
| `ModuleNotFoundError` | 從 Repo 根目錄執行 `python -m ...`，確認依賴已安裝 |
| 缺少原始 NPZ/NPY/Space Weather | 公開 Repo 不含資料；不要以不同來源或人造資料冒充實測 |
| Invalid binding / SHA mismatch | 停止執行，重新核對來源、絕對／相對位置與獨立保存的 Hash；不可改 Hash 迎合檔案 |
| Output directory already exists | 使用新的命名，保留原輸出，不強制覆蓋 |
| `OPENAI_API_KEY is not configured` | Live 模式才需要 Key；使用 Shell 環境變數，勿提交或列印 |
| `APITimeoutError` 或 `model_adapter_error` | 查 `adapter_error.json`；保存失敗紀錄。單次 Launcher 不可重跑 |
| `invalid_response_envelope` / `invalid_model_call` | 模型格式不符；不能把失敗回應補成一份假 Assessment |
| `validation_issues` 不為空 | 分辨 Evidence Integrity／Scientific Consistency 與僅供人工審查的 Interpretation Advisories |
| `abstained_no_assessment` | 看 `stop_reason`；可能是技術錯誤，不一定是科學棄權 |
| `ready_for_human_review` | 技術檢查通過；**仍需**研究者審查 |

遇到問題時應保存 `run_record.json`、安全的錯誤摘要及原始檔案 Hash；**不要**發佈憑證、私有資料或未審查的模型原始 payload。

## 10. 已完成的真實 Live 驗證與後續展示

2026-12-08，研究者於 Windows 本機啟動一次有明確 Hash 與授權的 Tohoku 2011 Post-Spatial Astra High Live Run。該執行從新的 Evidence Collection 開始，在**同一輪**完成 8 次唯讀工具檢索、第 9 次提交 Draft，Python 對原始 Draft 驗證通過，保存 `ready_for_human_review`，並由獨立 Process Outcome 報告 `uninterrupted_workflow_verified=true`。沒有 Recovery、SDK 自動重試、Framework 重新執行或科學自動批准。

**這是一個案例、一次完整執行的技術驗收，不是對模型可靠率、地震預測效能或因果機制的統計證明。** 早先完整 Live Run 逾時與獨立 Recovery 成功的歷史紀錄仍保持分開。見 [2026-12-08 Live Verification Summary](live_verification_20261208.md)。

未來口試 GUI 可先採用 **Replay Mode**：讀取研究者審核過的本機 `agent_trace.json`、Draft Validation 和 Assessment，逐步播放實際工具呼叫與科學評估。這個介面**尚未實作**。地端 LLM Backend 也尚未實作，應在完成 User Guide 與 GUI 階段後另行比較。

## 11. 一頁學習路線（推薦順序）

| 階段 | 你能做什麼 | 完成條件 |
| --- | --- | --- |
| A. 安裝 | 安裝 Python 依賴、找到 CLI | `--help` 正常 |
| B. 離線測試 | 執行 Focused Tests | 測試結果可解釋 |
| C. 合成案例 | 完成 Tohoku/Afghanistan Synthetic Demo | 能辨認 FakeModel |
| D. 案例設定 | 使用 `case-info` 讀取設定 | 理解 UTC、cadence、k 與 window |
| E. 真實資料準備 | 綁定已驗證原始資料及 Saved Evidence | 所有必需來源／Hash 核對一致 |
| F. Agent 評估 | 分清 Pre-/Post-Spatial 與 Live／Offline | 使用經授權的新輸出、可讀 Trace |
| G. Human Review | 解讀 Draft、Validator 與科學假說 | 記錄獨立人工決定 |
| H. 展示與部署 | Replay GUI／Local LLM（未來） | 不改寫歷史原始 Trace |

進階使用者可閱讀 [Framework API Reference](framework_reference.md)、[HITL Architecture](e2e_hitl_mvp.md)、[MVP-04 Closeout](mvp04_closeout.md)。若公開頁面與舊 Runbook 的狀態衝突，請優先使用本手冊、目前 CLI 的 `--help` 和最新版 Closeout；歷史執行命令及單次 Launcher 均不可視為新的執行授權。

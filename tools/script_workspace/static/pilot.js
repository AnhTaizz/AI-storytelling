(function () {
  "use strict";

  const WEIGHTS = [0.25, 0.20, 0.15, 0.15, 0.10, 0.10, 0.05];
  const RUBRIC_LABELS = [
    "1. Trung thực nguồn (25%)",
    "2. Tự nhiên tiếng Việt (20%)",
    "3. Nhịp kể & nén (15%)",
    "4. Cảm xúc & nhân vật (15%)",
    "5. Thoại & ngôi kể (10%)",
    "6. Hài hước tiết chế (10%)",
    "7. Sẵn sàng TTS (5%)"
  ];

  let activeSession = null;
  let selectedBeatIndex = 0;

  async function apiPost(path, payload) {
    const res = await fetch(path, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(payload || {})
    });
    const data = await res.json();
    if (!res.ok) {
      throw new Error(data.error || ("HTTP " + res.status));
    }
    return data;
  }

  function injectStyles() {
    const style = document.createElement("style");
    style.textContent = `
      #pilotOfflineBanner {
        background: #0f766e; color: #f0fdfa; padding: 6px 14px; font-size: 13px;
        font-weight: 600; display: flex; justify-content: space-between; align-items: center;
      }
      #navPilotBtn {
        margin-left: 12px; padding: 5px 12px; border-radius: 6px; border: 1px solid #0f766e;
        background: #14b8a6; color: #042f2e; font-weight: 700; cursor: pointer;
      }
      #pilotView {
        max-width: 1280px; margin: 16px auto; padding: 16px; background: #ffffff;
        color: #0f172a; border: 1px solid #cbd5e1; border-radius: 10px;
      }
      .pilot-grid { display: grid; grid-template-columns: repeat(auto-fit, minmax(220px, 1fr)); gap: 10px; }
      .pilot-split { display: grid; grid-template-columns: 1fr 1fr; gap: 14px; margin-top: 12px; }
      @media (max-width: 900px) { .pilot-split { grid-template-columns: 1fr; } }
      .pilot-card { border: 1px solid #cbd5e1; border-radius: 8px; padding: 12px; margin-top: 12px; background: #f8fafc; }
      .pilot-card h3 { margin: 0 0 8px 0; font-size: 15px; }
      .pilot-pre { white-space: pre-wrap; background: #0f172a; color: #e2e8f0; padding: 10px; border-radius: 6px; font-size: 12px; max-height: 220px; overflow: auto; }
      .pilot-warn { background: #fef3c7; border-left: 4px solid #d97706; padding: 8px 10px; margin: 8px 0; font-size: 13px; }
      .pilot-err { background: #fee2e2; border-left: 4px solid #dc2626; padding: 8px 10px; margin: 8px 0; font-size: 13px; color: #991b1b; }
      .pilot-ok { background: #dcfce7; border-left: 4px solid #16a34a; padding: 8px 10px; margin: 8px 0; font-size: 13px; color: #166534; }
      #pilotView input, #pilotView select, #pilotView textarea {
        width: 100%; box-sizing: border-box; padding: 6px 8px; border: 1px solid #94a3b8; border-radius: 5px;
      }
      #pilotView button {
        padding: 7px 12px; border-radius: 6px; border: 1px solid #334155; background: #1e293b; color: #f8fafc; cursor: pointer;
      }
      #pilotView button.secondary { background: #e2e8f0; color: #0f172a; }
    `;
    document.head.appendChild(style);
  }

  function buildUI() {
    const banner = document.createElement("div");
    banner.id = "pilotOfflineBanner";
    banner.innerHTML = '<span>PILOT OFFLINE · KHÔNG GỌI API · DỮ LIỆU CÔ LẬP</span><span id="pilotBannerMeta">Chi phí API ngoài: $0.00</span>';
    document.body.insertBefore(banner, document.body.firstChild);

    const header = document.querySelector("header");
    const navBtn = document.createElement("button");
    navBtn.id = "navPilotBtn";
    navBtn.type = "button";
    navBtn.textContent = "Pilot Offline";
    if (header) header.appendChild(navBtn);

    const view = document.createElement("section");
    view.id = "pilotView";
    view.hidden = true;
    view.innerHTML = `
      <div style="display:flex;justify-content:space-between;align-items:center;flex-wrap:wrap;gap:8px">
        <h2 style="margin:0">AI-Storytelling Studio · Pilot Offline (P1-02)</h2>
        <div style="display:flex;gap:8px;align-items:center">
          <select id="pilotSessionSelect" style="width:auto;min-width:260px"></select>
          <button type="button" id="pilotRefreshBtn" class="secondary">Tải lại danh sách</button>
          <button type="button" id="pilotCloseBtn" class="secondary">Quay lại Studio</button>
        </div>
      </div>

      <div class="pilot-card">
        <h3>1. Tạo phiên Pilot mới (MOCK / REPLAY)</h3>
        <div class="pilot-grid">
          <label>Mã truyện (story_id)<input id="pilotStoryId" value="roshidere_pilot"></label>
          <label>Tên truyện<input id="pilotStoryTitle" value="Roshidere Pilot Demo"></label>
          <label>Chương bắt đầu<input id="pilotChapterStart" type="number" min="1" value="1"></label>
          <label>Chương kết thúc<input id="pilotChapterEnd" type="number" min="1" value="3"></label>
          <label>Giới hạn spoiler (cutoff)<input id="pilotCutoff" type="number" min="1" value="4"></label>
          <label>Thời lượng mục tiêu (phút)
            <select id="pilotDuration"><option value="30">30 phút</option><option value="45">45 phút</option><option value="60">60 phút</option></select>
          </label>
          <label>Tốc độ đọc (WPM)
            <select id="pilotWpm"><option value="180">180 WPM</option><option value="200" selected>200 WPM</option><option value="220">220 WPM</option></select>
          </label>
          <label>Phong cách<input id="pilotProfile" value="yuna_v51_romcom"></label>
          <label>Chế độ nguồn
            <select id="pilotMode"><option value="MOCK">MOCK (Fixture tổng hợp)</option><option value="REPLAY">REPLAY (Kịch bản đã xác minh)</option></select>
          </label>
          <label>Độ dài bản dịch đầy đủ (tùy chọn)<input id="pilotFullViRef" type="number" placeholder="VD: 12000"></label>
        </div>
        <div style="margin-top:8px">
          <label>Nội dung REPLAY (chỉ dùng khi chọn chế độ REPLAY)<textarea id="pilotReplayText" rows="3" placeholder="Dán kịch bản REPLAY đã xác minh tại đây..."></textarea></label>
        </div>
        <div style="margin-top:8px;display:flex;gap:8px;align-items:center">
          <button type="button" id="pilotCreateBtn">Chuẩn bị & Tải kịch bản</button>
          <span id="pilotCreateMsg"></span>
        </div>
      </div>

      <div id="pilotWorkspace" hidden>
        <div class="pilot-card">
          <h3>2. Chẩn đoán & Kế hoạch cảnh (Deterministic)</h3>
          <div id="pilotDiagnostics"></div>
          <div id="pilotFindings"></div>
        </div>

        <div class="pilot-card">
          <h3>3. Đọc song song & Biên tập từng beat</h3>
          <div style="margin-bottom:8px;display:flex;gap:8px;align-items:center;flex-wrap:wrap">
            <label style="width:auto">Chọn beat:<select id="pilotBeatSelect" style="width:auto;min-width:140px;margin-left:6px"></select></label>
            <span id="pilotRevisionBadge" style="font-weight:700"></span>
          </div>
          <div class="pilot-split">
            <div>
              <strong>Nguồn đối chiếu (Source Excerpts)</strong>
              <div id="pilotSourcePane" class="pilot-pre"></div>
            </div>
            <div>
              <strong>Nội dung kịch bản (Beat Editor)</strong>
              <textarea id="pilotBeatText" rows="7"></textarea>
              <div style="margin-top:6px">
                <label>Ghi chú sửa / giải quyết lỗi<input id="pilotResolutionNote" placeholder="Bắt buộc nếu đánh dấu giải quyết lỗi..."></label>
                <label style="display:flex;align-items:center;gap:6px;margin-top:4px">
                  <input id="pilotResolveFindingCheck" type="checkbox" style="width:auto"> Đánh dấu đã giải quyết lỗi Critical/High đang mở
                </label>
              </div>
              <div style="margin-top:8px;display:flex;gap:8px;flex-wrap:wrap">
                <button type="button" id="pilotDiffBtn" class="secondary">Xem Diff</button>
                <button type="button" id="pilotCancelEditBtn" class="secondary">Hủy chỉnh sửa</button>
                <button type="button" id="pilotSaveEditBtn">Lưu Revision mới</button>
              </div>
              <pre id="pilotDiffPreview" class="pilot-pre" hidden></pre>
              <div id="pilotEditMsg"></div>
            </div>
          </div>
          <div style="margin-top:10px">
            <strong>Lịch sử Revision:</strong>
            <div id="pilotRevisionHistory" style="font-size:13px;margin-top:4px"></div>
          </div>
        </div>

        <div class="pilot-card">
          <h3>4. Chấm điểm Owner Rubric (7 tiêu chí)</h3>
          <div id="pilotStaleBanner" class="pilot-warn" hidden></div>
          <div class="pilot-grid" id="pilotRubricInputs"></div>
          <div style="margin-top:8px;display:flex;gap:10px;align-items:center;flex-wrap:wrap">
            <label style="width:auto">Quyết định:
              <select id="pilotDecision" style="width:auto;margin-left:6px">
                <option value="UNDECIDED">UNDECIDED</option>
                <option value="APPROVE">APPROVE</option>
                <option value="REVISE">REVISE</option>
                <option value="REJECT">REJECT</option>
              </select>
            </label>
            <button type="button" id="pilotSaveReviewBtn">Lưu đánh giá</button>
            <span id="pilotScoreSummary" style="font-weight:700"></span>
          </div>
        </div>

        <div class="pilot-card">
          <h3>5. Xuất gói Voice Handoff (Atomic Export)</h3>
          <div style="display:flex;gap:8px;flex-wrap:wrap">
            <button type="button" id="pilotExportDraftBtn">Xuất gói DRAFT</button>
            <button type="button" id="pilotExportApprovedBtn" class="secondary">Xuất gói APPROVED</button>
          </div>
          <div id="pilotExportError" class="pilot-err" hidden></div>
          <div id="pilotExportResult" class="pilot-ok" hidden></div>
          <div id="pilotExportList" style="margin-top:8px;font-size:13px"></div>
        </div>
      </div>
    `;
    document.body.insertBefore(view, document.querySelector("main"));

    const rubHost = view.querySelector("#pilotRubricInputs");
    RUBRIC_LABELS.forEach((lbl, idx) => {
      const wrap = document.createElement("label");
      wrap.textContent = lbl;
      const inp = document.createElement("input");
      inp.type = "number"; inp.min = "0"; inp.max = "10"; inp.step = "0.5";
      inp.id = "pilotScore" + idx;
      wrap.appendChild(inp);
      rubHost.appendChild(wrap);
    });

    navBtn.addEventListener("click", async () => {
      const mainEl = document.querySelector("main");
      const showPilot = view.hidden;
      view.hidden = !showPilot;
      if (mainEl) mainEl.hidden = showPilot;
      if (showPilot) await refreshSessions();
    });

    view.querySelector("#pilotCloseBtn").addEventListener("click", () => {
      view.hidden = true;
      const mainEl = document.querySelector("main");
      if (mainEl) mainEl.hidden = false;
    });

    view.querySelector("#pilotRefreshBtn").addEventListener("click", refreshSessions);
    view.querySelector("#pilotSessionSelect").addEventListener("change", async (e) => {
      if (e.target.value) await loadSession(e.target.value);
    });

    view.querySelector("#pilotCreateBtn").addEventListener("click", async () => {
      const msg = view.querySelector("#pilotCreateMsg");
      msg.textContent = "";
      try {
        const payload = {
          story_id: view.querySelector("#pilotStoryId").value.trim(),
          story_title: view.querySelector("#pilotStoryTitle").value.trim(),
          chapter_start: Number(view.querySelector("#pilotChapterStart").value),
          chapter_end: Number(view.querySelector("#pilotChapterEnd").value),
          cutoff_chapter: Number(view.querySelector("#pilotCutoff").value),
          target_duration_min: Number(view.querySelector("#pilotDuration").value),
          wpm: Number(view.querySelector("#pilotWpm").value),
          profile: view.querySelector("#pilotProfile").value.trim(),
          mode: view.querySelector("#pilotMode").value,
          replay_text: view.querySelector("#pilotReplayText").value,
          full_vi_reference_units: view.querySelector("#pilotFullViRef").value.trim() || null
        };
        const created = await apiPost("/api/pilot_create", payload);
        await refreshSessions(created.session_id);
        renderSession(created);
        msg.textContent = "Đã tạo phiên " + created.session_id;
      } catch (err) {
        msg.textContent = "Lỗi: " + err.message;
      }
    });

    view.querySelector("#pilotBeatSelect").addEventListener("change", (e) => {
      selectedBeatIndex = Number(e.target.value) || 0;
      renderBeatEditor();
    });

    view.querySelector("#pilotDiffBtn").addEventListener("click", async () => {
      if (!activeSession) return;
      const newText = view.querySelector("#pilotBeatText").value;
      const res = await apiPost("/api/pilot_diff", {
        session_id: activeSession.session_id,
        beat_index: selectedBeatIndex,
        new_text: newText
      });
      const pre = view.querySelector("#pilotDiffPreview");
      pre.textContent = res.diff || "(Không có thay đổi)";
      pre.hidden = false;
    });

    view.querySelector("#pilotCancelEditBtn").addEventListener("click", () => {
      renderBeatEditor();
      view.querySelector("#pilotDiffPreview").hidden = true;
      view.querySelector("#pilotEditMsg").textContent = "Đã hủy chỉnh sửa chưa lưu.";
    });

    view.querySelector("#pilotSaveEditBtn").addEventListener("click", async () => {
      if (!activeSession) return;
      const editMsg = view.querySelector("#pilotEditMsg");
      editMsg.textContent = "";
      try {
        const resolveAll = view.querySelector("#pilotResolveFindingCheck").checked;
        const findingIds = resolveAll ? activeSession.unresolved_findings.map((f) => f.id) : [];
        const updated = await apiPost("/api/pilot_edit", {
          session_id: activeSession.session_id,
          beat_index: selectedBeatIndex,
          new_text: view.querySelector("#pilotBeatText").value,
          expected_revision: activeSession.revision,
          resolved_finding_ids: findingIds,
          resolution_note: view.querySelector("#pilotResolutionNote").value
        });
        renderSession(updated);
        view.querySelector("#pilotDiffPreview").hidden = true;
        editMsg.textContent = "Đã lưu Revision " + updated.revision;
      } catch (err) {
        editMsg.textContent = "Lỗi lưu: " + err.message;
      }
    });

    view.querySelector("#pilotSaveReviewBtn").addEventListener("click", async () => {
      if (!activeSession) return;
      const scores = [];
      for (let i = 0; i < 7; i++) {
        const v = view.querySelector("#pilotScore" + i).value.trim();
        scores.push(v === "" ? null : Number(v));
      }
      const decision = view.querySelector("#pilotDecision").value;
      const updated = await apiPost("/api/pilot_review", {
        session_id: activeSession.session_id,
        scores: scores,
        decision: decision
      });
      renderSession(updated);
    });

    async function doExport(approved) {
      if (!activeSession) return;
      const errEl = view.querySelector("#pilotExportError");
      const okEl = view.querySelector("#pilotExportResult");
      errEl.hidden = true; okEl.hidden = true;
      try {
        const exp = await apiPost("/api/pilot_export", {
          session_id: activeSession.session_id,
          approved_export: approved
        });
        okEl.innerHTML =
          `Xuất thành công <strong>${exp.review_tag}</strong> (export_id: <code>${exp.export_id}</code>)<br>` +
          `Thư mục: <code>${exp.package_dir}</code><br>` +
          `txt_bytes_sha256: <code>${exp.txt_bytes_sha256}</code><br>` +
          `<a href="/pilot_download?export_id=${encodeURIComponent(exp.export_id)}&kind=txt">Tải TXT</a> · ` +
          `<a href="/pilot_download?export_id=${encodeURIComponent(exp.export_id)}&kind=sidecar">Tải Voice Sidecar</a> · ` +
          `<a href="/pilot_download?export_id=${encodeURIComponent(exp.export_id)}&kind=manifest">Tải Manifest</a>`;
        okEl.hidden = false;
        await loadSession(activeSession.session_id);
      } catch (err) {
        errEl.textContent = "Bị chặn: " + err.message;
        errEl.hidden = false;
      }
    }

    view.querySelector("#pilotExportDraftBtn").addEventListener("click", () => doExport(false));
    view.querySelector("#pilotExportApprovedBtn").addEventListener("click", () => doExport(true));
  }

  async function refreshSessions(selectId) {
    const res = await apiPost("/api/pilot_list", {});
    const sel = document.getElementById("pilotSessionSelect");
    sel.innerHTML = '<option value="">-- Chọn phiên đã lưu --</option>';
    (res.sessions || []).forEach((s) => {
      const opt = document.createElement("option");
      opt.value = s.session_id;
      opt.textContent = `${s.story_title} [${s.mode}] rev ${s.revision} (${s.target_duration_min}m@${s.wpm})`;
      sel.appendChild(opt);
    });
    if (selectId) {
      sel.value = selectId;
    } else if (res.sessions && res.sessions.length > 0 && !activeSession) {
      sel.value = res.sessions[0].session_id;
      await loadSession(res.sessions[0].session_id);
    }
  }

  async function loadSession(sessionId) {
    const data = await apiPost("/api/pilot_get", { session_id: sessionId });
    renderSession(data);
  }

  function renderBeatEditor() {
    if (!activeSession) return;
    const sec = activeSession.sections[selectedBeatIndex] || activeSession.sections[0];
    document.getElementById("pilotBeatText").value = sec ? sec.text : "";
    const refs = (sec && sec.source_refs) || [];
    const excerpts = activeSession.source_excerpts || {};
    const lines = refs.map((r) => `${r}: ${excerpts[r] || "(Không có đoạn trích nguồn)"}`);
    if (!lines.length) {
      Object.keys(excerpts).forEach((k) => lines.push(`${k}: ${excerpts[k]}`));
    }
    document.getElementById("pilotSourcePane").textContent = lines.join("\n\n");
  }

  function renderSession(sess) {
    activeSession = sess;
    document.getElementById("pilotWorkspace").hidden = false;
    document.getElementById("pilotRevisionBadge").textContent =
      `Revision: ${sess.revision} | Mode: ${sess.mode} | Hash: ${sess.content_hash.slice(0, 19)}...`;

    const d = sess.diagnostics;
    const p = sess.scene_plan;
    document.getElementById("pilotDiagnostics").innerHTML =
      `<div>Độ dài hiện tại: <strong>${d.units}</strong> đơn vị (~${d.est_minutes_at_wpm} phút @ ${sess.wpm} WPM) | ` +
      `Mục tiêu: <strong>${d.target_units}</strong> đơn vị (${sess.target_duration_min} phút) | ` +
      `Nén kế hoạch: <strong>${p.planned_compression_pct}</strong> | Nén thực tế: <strong>${p.actual_compression_pct}</strong></div>` +
      `<div>Provider API calls: <strong>${d.provider_dispatch_count}</strong> | Judge: <code>${d.judge_status}</code></div>` +
      (d.warnings.length ? `<div class="pilot-warn">${d.warnings.join("<br>")}</div>` : "");

    const fEl = document.getElementById("pilotFindings");
    if (sess.unresolved_findings && sess.unresolved_findings.length) {
      fEl.innerHTML = `<div class="pilot-warn"><strong>Lỗi Critical/High chưa giải quyết (${sess.unresolved_findings.length}):</strong> ` +
        sess.unresolved_findings.map((f) => `[${f.id}/${f.severity}] ${f.summary}`).join(" ; ") + `</div>`;
    } else {
      fEl.innerHTML = `<div class="pilot-ok">Không còn lỗi Critical/High đang mở.</div>`;
    }

    const beatSel = document.getElementById("pilotBeatSelect");
    beatSel.innerHTML = "";
    sess.sections.forEach((s, idx) => {
      const opt = document.createElement("option");
      opt.value = String(idx);
      opt.textContent = `${s.beat_id || ("B" + (idx + 1))} (${(s.source_refs || []).join(", ")})`;
      beatSel.appendChild(opt);
    });
    if (selectedBeatIndex >= sess.sections.length) selectedBeatIndex = 0;
    beatSel.value = String(selectedBeatIndex);
    renderBeatEditor();

    document.getElementById("pilotRevisionHistory").innerHTML = (sess.revisions || [])
      .map((r) => `• Rev ${r.revision} — <code>${r.content_hash.slice(0, 19)}</code> — ${r.note}`)
      .join("<br>");

    const rev = sess.owner_review || {};
    const staleEl = document.getElementById("pilotStaleBanner");
    if (sess.review_stale || rev.status === "STALE_AFTER_EDIT") {
      staleEl.textContent = "STALE_AFTER_EDIT: Nội dung đã thay đổi sau lần chấm điểm trước. Cần chấm lại trước khi xuất APPROVED.";
      staleEl.hidden = false;
    } else {
      staleEl.hidden = true;
    }
    const sc = rev.scores || [];
    for (let i = 0; i < 7; i++) {
      document.getElementById("pilotScore" + i).value = sc[i] !== undefined && sc[i] !== null ? String(sc[i]) : "";
    }
    document.getElementById("pilotDecision").value = rev.decision || "UNDECIDED";
    document.getElementById("pilotScoreSummary").textContent =
      `Trạng thái: ${rev.status || "NOT_REVIEWED"}` +
      (rev.weighted_total !== null && rev.weighted_total !== undefined ? ` | Tổng trọng số: ${Number(rev.weighted_total).toFixed(2)}` : "");

    document.getElementById("pilotExportList").innerHTML = (sess.exports || [])
      .map((e) => `• [${e.review_tag}] Rev ${e.revision} — <code>${e.export_id}</code> — sha256: <code>${e.txt_bytes_sha256.slice(0, 16)}...</code>`)
      .join("<br>");
  }

  async function init() {
    try {
      const res = await fetch("/api/studio_info");
      if (!res.ok) return;
      const info = await res.json();
      if (!info.pilot_enabled) return;
      injectStyles();
      buildUI();
    } catch (_err) {
      // Studio standard mode or offline error: stay silent
    }
  }

  if (document.readyState === "loading") {
    document.addEventListener("DOMContentLoaded", init);
  } else {
    init();
  }
})();

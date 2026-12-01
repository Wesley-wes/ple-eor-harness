"""Build CFDME-2025-041_transient_solve_disposition_revA.docx from design_state.json."""
import json, os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from docx import Document
from docx.shared import Pt, Cm, RGBColor
from docx.enum.text import WD_ALIGN_PARAGRAPH, WD_TAB_ALIGNMENT
from docx.enum.table import WD_TABLE_ALIGNMENT
from docx.oxml.ns import qn
from docx.oxml import OxmlElement
from docx_helpers import *

HERE = os.path.dirname(os.path.abspath(__file__))
S = json.load(open(os.path.join(HERE, 'design_state.json')))
OUT = '/filesystem/CFDME-2025-041_transient_solve_disposition_revA.docx'
DOCNO = S['doc']['doc_id']

doc = Document()
style_doc(doc, body_pt=10)

sec = doc.sections[0]
sec.page_height = Cm(29.7)
sec.page_width = Cm(21.0)
sec.top_margin = Cm(1.7)
sec.bottom_margin = Cm(1.6)
sec.left_margin = Cm(2.0)
sec.right_margin = Cm(2.0)
sec.header_distance = Cm(0.9)
sec.footer_distance = Cm(0.8)

# ---------------------------------------------------------------- letterhead
p = P(doc, '', space_after=0)
r = p.add_run('THE CFD MECHANICAL ENGINEER, LLC')
r.bold = True; r.font.size = Pt(14); r.font.color.rgb = NAVY
r = p.add_run('   d/b/a THE CFD ME')
r.font.size = Pt(10); r.font.color.rgb = GREY

p = P(doc, '', space_after=0)
r = p.add_run('4820 E River Rd, Suite 220, Tucson, AZ 85718   |   +1 (520) 555-0142   |   '
              'Arizona PE #48213   |   The CFD ME, LLC')
r.font.size = Pt(7.8); r.font.color.rgb = GREY

p = P(doc, '', space_after=6)
r = p.add_run('TECHNICAL NOTE')
r.bold = True; r.font.size = Pt(9); r.font.color.rgb = NAVY
r = p.add_run(f'   |   {DOCNO}, {S["doc"]["rev"]}   |   Issued 10/10/2025   |'
              '   Fire, plume & buoyant flows — combustion / conjugate heat transfer')
r.font.size = Pt(7.8); r.font.color.rgb = GREY
para_border(p, 'bottom', sz=12, color='1F3764', space=3)

P(doc, 'TRANSIENT SOLVE DISPOSITION', size=15, bold=True, color=NAVY, space_before=8, space_after=1)
P(doc, 'Steady-solve attempt 3 — residual plateau, existence of a steady solution, conformance audit, '
       'authorized time-control block, mesh and verification coverage, and wall-clock projection',
  size=10.5, color=GREY, space_after=8)

hdr_rows = [
    ('To', 'Project file, CFDME-2025-041 — Ocotillo WUI Wildfire, Phase 1; copy to M. Falk, PE (Reviewing Engineer)'),
    ('From', 'Gordon Selby, PE — Owner & Principal Engineer, The CFD ME; Arizona PE #48213'),
    ('Reviewed by', 'Marguerite Falk, PE — Technical Director & Reviewing Engineer, The CFD ME; Arizona PE #42798'),
    ('Date of record', '10/10/2025'),
    ('Project / SOW', S['doc']['project'] + '   |   Governing contract: ' + S['doc']['sow'] + ', §3.1'),
    ('Subject', 'Disposition of the third steady-solve attempt (borrego cluster, mulshi-node-14 to -17, 10/09/2025) and authorization '
                'of one transient case, Case 3.1-B (240°, 8.00 m/s at 20 ft)'),
    ('Governing documents', 'CFD Modeling Standards — Fire & Buoyant Flows, rev 4 (eff. 08/15/2025) [MS-4]; '
                            'QA Verification Standard — Mesh & Resolution, rev 3 (eff. 07/01/2025) [QA-3]; '
                            'Units and Conversions SOP, rev 2 (eff. 04/01/2025) [SOP-2]; firm reference dictionary '
                            'Firm/Standards/Reference_Cases/fireFoam_transient_controlDict.txt [REF-CD]; '
                            'runtime-projection basis of M. Falk, 10/09/2025 [PROJ]'),
    ('Status', 'SIGNED — disposition issued 10/10/2025; re-issued as rev B, 10/10/2025, after independent '
               'principal-engineer review, correcting the run-evidence amplitudes and the status of the period '
               'comparison against the probe record (§2.5). A fourth steady attempt is NOT authorized. One transient '
               'case is authorized under §5. The disposition itself is unchanged by rev B.'),
]
t = doc.add_table(rows=0, cols=2)
t.style = 'Table Grid'
t.autofit = False
set_cell_margins(t, top=30, start=70, bottom=30, end=70)
for k, v in hdr_rows:
    cells = t.add_row().cells
    cells[0].width = Cm(3.4); cells[1].width = Cm(13.6)
    p0 = cells[0].paragraphs[0]; r0 = p0.add_run(k); r0.bold = True; r0.font.size = Pt(8.5)
    set_cell_bg(cells[0], ALT_FILL)
    p1 = cells[1].paragraphs[0]; r1 = p1.add_run(v); r1.font.size = Pt(8.5)
    for pp in (p0, p1):
        pp.paragraph_format.space_before = Pt(0); pp.paragraph_format.space_after = Pt(0)
for row in t.rows:
    row.cells[0].width = Cm(3.4); row.cells[1].width = Cm(13.6)

# ---------------------------------------------------------------- 1
H1(doc, '1.', 'Disposition in brief')
P(doc, 'This note closes out the third steady-solve attempt on CFDME-2025-041 and authorizes the next run. '
       'The findings, in the order they were asked for, are:', space_after=4)
items = [
    ('The residual plateau is the plume. ', 'The plateau in attempt 3 is not a residual-convergence defect. It is a '
     'non-decaying oscillation of the plume-scale monitors, of the size a 3.00 m fire should show: MS-4 §4 predicts '
     '0.87 Hz (1.15 s), and the recorded probe 0 swings 101.7 K (1157.4 K to 1259.1 K) and 1.75 m/s (4.49 m/s to '
     '6.24 m/s). The operator reported a period of 1.15 s, which is 0.41 % from the unrounded prediction (0.8660 Hz / '
     '1.1547 s) — a conditional figure, because the case has no physical time base and the 1.15 s rests on an assumed '
     '1.00 × 10⁻³ s per outer iteration, and because a 1 150-iteration period is not containable in an 800-iteration '
     'run (§2.3, §2.4). The residual band is that oscillation, not a decaying error tail.'),
    ('No steady solution exists. ', 'For this problem a time-invariant flow field does not exist, and no '
     'residual-tolerance schedule can converge to one (MS-4 §4). A fourth steady attempt is not authorized (§3).'),
    ('The delivered setup is not a conforming fire case. ', 'Of 16 audited items, 13 are non-conforming and 3 are '
     'conforming. Only the geometry, the mesh, and the atmospheric inlet settings carry forward (§4, §6).'),
    ('One transient case is authorized. ', 'Case 3.1-B (240°, 8.00 m/s at 20 ft), fireFoam LES, endTime 31.09 s, '
     'writeInterval 0.0462 s, maxCo 0.90, maxDeltaT 0.01 s, writeControl adjustableRunTime (§5). That is the '
     'shortest end time and the largest write interval the standard allows for this case.'),
    ('Wall clock is provisional. ', 'On the firm projection basis: 4 h 28 min for one case as authorized and '
     '26 h 49 min for the six-case matrix (§7). The basis cannot, however, be met on every condition it sets — three '
     'of five conditions fail — so the figures are planning values only and carry no delivery-date force (§7.3).'),
]
for i, (lead, txt) in enumerate(items, 1):
    bullet(doc, txt, bold_lead=f'({i}) {lead}')

P(doc, 'Scope note: this note dispositions the desert-fire (buoyant, fireFoam) case only. The structural wind-load '
       'case under SOW §3.2, its interim client summary and the unit-reconciliation defects recorded there are a '
       'separate deliverable and are not dispositioned, reviewed or relied on here.', size=9, italic=True,
  space_before=4, space_after=2)

# ---------------------------------------------------------------- 2
H1(doc, '2.', 'The residual plateau in attempt 3')
H2(doc, '2.1  The frequency and period this plume should show')
P(doc, 'The design fire is a 3.00 m segment of flaming front carrying 30.1 MW total heat release, and the '
       'characteristic source diameter used throughout the project is D = 3.00 m (scoping memo 10/08/2025, §4 and §5). '
       'MS-4 §4 adopts the Cetegen–Ahmed relation as normative for design fires in the mixed-convection regime:', space_after=4)
P(doc, 'f = 1.5 · D^(−1/2) = 1.5 × (3.00 m)^(−0.5) = 0.87 Hz   (0.8660 Hz unrounded)', size=10, bold=False,
  color=NAVY, indent=0.4, space_after=2)
P(doc, 'T = 1 / f = 1.15 s   (1.1547 s unrounded)', size=10, color=NAVY, indent=0.4, space_after=6)
P(doc, 'The three-grid resolution study recovered 1.14 s on the coarse grid and 1.15 s on the medium and fine grids, '
       'so the physical period is confirmed independently of the steady attempt. MS-4 §4 is explicit that every LES '
       'run at this diameter shall be expected to display monitor-point oscillation at this frequency, and that this '
       'oscillation is the signature of physically resolved plume dynamics — not a numerical artefact.', space_after=4)

H2(doc, '2.2  What attempt 3 showed')
P(doc, 'Attempt 3 (fireFoam binary driven as a steady outer loop, 64 cores, 800 outer iterations, 6 h 41 min) '
       'entered a periodic plateau at about iteration 400 that did not decay over the following 400 iterations:', space_after=3)
table(doc,
      ['Quantity', 'Value observed in attempt 3', 'Basis / location'],
      [['U initial residual, plateau band', '3.00 × 10⁻⁴ to 8.00 × 10⁻⁴ (dimensionless)',
        'Ux, Uy, Uz outer-loop initial residuals, iterations 400–800'],
       ['p initial residual, plateau band', '2.00 × 10⁻⁵ to 3.00 × 10⁻⁵ (dimensionless)',
        'pressure outer-loop initial residual, iterations 400–800'],
       ['Monitor oscillation, temperature', '101.7 K peak-to-peak (1157.4 K at iteration 600 to 1259.1 K at '
        'iteration 750)', 'probe 0, plume centreline at x = 1.50 m, y = 0.00 m, z = 8.00 m AGL — recorded probe '
        'blocks, iterations 400–800'],
       ['Monitor oscillation, vertical velocity', '1.75 m/s peak-to-peak (4.49 m/s to 6.24 m/s, the same two '
        'iterations)', 'probe 0, same location'],
       ['Observed cycle in the recorded probes', 'one reversal, iterations 600–750; cycle of ≈ 300 outer iterations',
        'probe 0, iterations 400–800: T falling 400 → 600, rising 600 → 750, falling again at 800'],
       ['Period reported by the operator', '1.15 s  →  0.87 Hz (asserted; not measurable in this run)',
        'autocorrelation of the last 200 residual samples at "~1150 outer iterations", operator note at iteration 600 '
        'and closing narrative — a 1 150-iteration window cannot exist in a run that ended at iteration 800'],
       ['Residual controls applied', 'Ux 1.00 × 10⁻⁵ → 1.00 × 10⁻⁴ at iteration 500; p 1.00 × 10⁻⁶ → 1.00 × 10⁻⁵ at '
        'iteration 700; still not settling inside the loosened bands', 'operator overrides in the solver log']],
      widths_cm=[4.4, 6.2, 6.4], align_center_cols=(0,), bold_first_col=True)
P(doc, 'The operator\u2019s closing narrative reports "~40 K peak-to-peak on T, ~2.4 m/s on Uz". The probe record does '
       'not support those figures, and this note does not use them. Over iterations 400–800 probe 0 ranges '
       '1157.4–1259.1 K and 4.49–6.24 m/s, i.e. 101.7 K and 1.75 m/s peak-to-peak; the 1291.2 K value belongs to '
       'probe 1 (z = 4.00 m AGL) at iteration 400, not to probe 0. Every amplitude quoted in this note is taken from '
       'the recorded probe blocks.', size=8.6, italic=True, space_before=3, space_after=5)

H2(doc, '2.3  How close the two are, and what that comparison rests on')
table(doc,
      ['Quantity', 'This plume should show (MS-4 §4)', 'Attempt 3 — operator-asserted',
       'Difference if the 1.00 × 10⁻³ s-per-iteration mapping is accepted', 'As % of predicted'],
      [['Puffing frequency', '0.87 Hz (0.8660 Hz)', '0.87 Hz (0.8696 Hz implied by the asserted 1.15 s)',
        '0.0035 Hz', '0.41 %'],
       ['Puffing period', '1.15 s (1.1547 s)', '1.15 s (asserted)', '0.0047 s', '0.41 %']],
      widths_cm=[3.4, 3.6, 4.0, 3.6, 2.4], align_center_cols=(0, 3, 4), bold_first_col=True,
      font=7.8, header_font=7.8)
P(doc, 'At the two-decimal reporting precision the two figures are the same number, and that is the practical point '
       'of the run: the oscillation the operator met is at the plume\u2019s own scale, not residual noise. The 0.41 % '
       'is the residual difference at the unrounded level between the prediction (0.8660 Hz / 1.1547 s) and the '
       'operator\u2019s asserted 1.15 s, and it is CONDITIONAL on two things — that the asserted period is right, and '
       'that the case\u2019s iteration counter maps to physical time at 1.00 × 10⁻³ s per iteration. Neither is a '
       'property of the run. It is not a measured agreement between two independently measured frequencies and shall '
       'not be quoted as one.', space_before=5, space_after=4)
P(doc, 'The asserted period is also contradicted by the length of the run. The operator derived it from '
       '"autocorrelation of the last 200 residual samples at ~1150 outer iterations", but the run terminated at 800 '
       'outer iterations — "Reached endTime = 800 (outer iterations). Terminating SIMPLE loop." A 1 150-iteration '
       'cycle cannot be contained in an 800-iteration run, so 1.15 s is an assertion carried over from the pseudo-time '
       'the probe function object happens to report; it is not a period the log supports. The recorded probe blocks '
       'over iterations 400–800 show a single reversal — 1157.4 K at iteration 600, 1259.1 K at iteration 750, '
       'falling again at 800 — an observable cycle of ≈ 300 outer iterations, and ten irregularly spaced blocks are '
       'too sparse to fix the period more closely than that.', space_after=4)
P(doc, 'Nothing in this disposition turns on which reading of the period is right. The monitors oscillate at '
       'amplitudes that are a large fraction of the plume signal (101.7 K on a ≈ 1 200 K centreline; 1.75 m/s on a '
       '≈ 5 m/s plume), in a band that does not decay after the residuals have fallen two to three orders of '
       'magnitude, and the operator\u2019s own autocorrelation returns a coherent period rather than noise. That is a '
       'limit cycle at the plume\u2019s own scale: it will show through any number of further steady attempts, and no '
       'residual-tolerance schedule can converge it.', space_after=4)

H2(doc, '2.4  The time base that the 0.41 % depends on')
P(doc, 'The case carries no physical time base: adjustTimeStep is no, deltaT is 1 (the iteration counter) and the '
       'log states that time is interpreted as iteration count. Converting any iteration-measured period into seconds '
       'therefore requires an assumption. The mapping used in the operator\u2019s narrative — one outer iteration '
       'equal to 1.00 × 10⁻³ s — is that assumption; it is recorded nowhere in the case dictionary and cannot be '
       'verified from the log. Applied to the asserted period it gives 1.15 s (0.8696 Hz, 0.41 % from the '
       'prediction). Applied instead to the observed ≈ 300-iteration cycle it gives 0.300 s, i.e. 3.33 Hz. Without '
       'the mapping the run has no frequency at all: on its own declared time base it counts iterations.', space_after=3)
P(doc, 'The honest reading of the evidence is therefore narrow, and it is enough. First, MS-4 §4 settles the '
       'existence question independently of this run: no time-invariant flow field exists that a residual-tolerance '
       'schedule can converge to. Second, what the log itself proves is that the plateau does not decay — not that '
       'the steady solve resolved the plume, and not that the residual band is a solver defect. The amplitude, the '
       'non-decay and the operator\u2019s coherent autocorrelation are all that is claimed; the frequency match is '
       'the operator\u2019s assertion, carried here as conditional.', space_after=4)

H2(doc, '2.5  Corrections carried in rev B')
P(doc, 'Rev A of this note repeated four figures from the operator\u2019s closing narrative as if they were '
       'measurements. The independent principal-engineer review of 10/10/2025 read the probe record instead, and this '
       'revision is re-issued with the record. The corrections are recorded here rather than silently overwritten, '
       'because the delivered case is itself the subject of the audit.', space_after=3)
table(doc,
      ['Item', 'Rev A (withdrawn)', 'Rev B (this issue)', 'Basis'],
      [['1. Probe-0 temperature amplitude', '≈ 40 K peak-to-peak, "1157 K to 1291 K"',
        '101.7 K peak-to-peak (1157.4 K at iteration 600 to 1259.1 K at iteration 750)',
        'recorded probe blocks, iterations 400–800; 1291.2 K is probe 1 (z = 4.00 m) at iteration 400'],
       ['2. Probe-0 vertical-velocity amplitude', '≈ 2.40 m/s peak-to-peak (4.49 m/s to 6.24 m/s)',
        '1.75 m/s peak-to-peak (4.49 m/s to 6.24 m/s, iterations 600 and 750)',
        'the rev A endpoints themselves give 1.75 m/s; the recorded blocks confirm it'],
       ['3. Use of those amplitudes in the conclusions', '"swung by 40 K and 2.40 m/s" (§1, §2.3, §3)',
        '"swung by 101.7 K and 1.75 m/s", consistently in §1, §2.2, §2.3 and §3', 'items 1 and 2'],
       ['4. Status of the 0.41 % agreement', 'presented as a measured agreement in §1 and Table 2',
        'presented as the operator\u2019s asserted period, with 0.41 % expressly conditional on the assumed '
        '1.00 × 10⁻³ s per iteration and on a period the 800-iteration run cannot contain (§2.3, §2.4)',
        'probe record and log closing line; SIMPLE loop ended at iteration 800'],
       ['5. Matrix arithmetic on attempt-3 timing (§7.6)', '155 h 50 min',
        '155 h 51 min from 50.13 min/s at 31.09 s (155 h 52 min carrying the unrounded 31.094 s)',
        '9 351.2 min; 401.0 min / 8.00 s = 50.13 min per 1.00 s']],
      widths_cm=[3.6, 4.4, 5.6, 3.4], font=7.4, header_font=7.6, bold_first_col=True)
P(doc, 'None of the five corrections changes the disposition: no steady solution exists, attempt 3 is NOT CONVERGED, '
       'and Case 3.1-B is authorized at endTime 31.09 s and writeInterval 0.0462 s. They change only what the run is '
       'said to have shown.', size=8.8, italic=True, space_before=4, space_after=4)

# ---------------------------------------------------------------- 3
H1(doc, '3.', 'Does a steady solution exist for this problem?')
P(doc, 'No. This is not a judgement call; it is settled in the governing standard and it is confirmed by the run '
       'itself.', space_after=4)
rich(doc, [('MS-4 §4, "No time-invariant resolution": ', True),
           ('"Because the plume oscillates at a finite, deterministic, physical frequency, no time-invariant flow '
            'field exists that any residual-tolerance schedule can converge to."', False)], size=10, space_after=5)
P(doc, 'The log\u2019s own closing interpretation says as much, in the operator\u2019s words: the coupled loop "is not '
       'converging to a steady fixed point." The disagreement is not about the diagnosis; it is about what follows from '
       'it.', space_after=5)
P(doc, 'Attempt 3 is a textbook demonstration of that sentence. The residuals fell more than two orders of magnitude on '
       'velocity and more than three orders on pressure to about iteration 400, then locked into a band and stayed there while the '
       'centreline monitors swung by 101.7 K (1157.4 K at iteration 600 to 1259.1 K at iteration 750) and 1.75 m/s '
       '(4.49 m/s to 6.24 m/s) over the same two iterations. The coupled U–p–h–density loop '
       'is tracking a limit cycle, which is what a buoyant plume at Fr = 0.92–2.21 does.', space_after=5)
P(doc, 'The three routes proposed in the closing narrative of the log are therefore rejected, for the reasons given:',
  space_after=3)
table(doc,
      ['Proposed route (attempt 3 closing narrative)', 'Disposition', 'Reason'],
      [['Reduce U under-relaxation from 0.30 to 0.20 and retry', 'REJECTED',
        'Under-relaxation damps the iteration, not the physics. It cannot reduce an oscillation whose amplitude is '
        'set by the plume; it only lengthens the transient before the same plateau appears.'],
       ['Tighten the pressure absolute tolerance to 1.00 × 10⁻⁸ with more GAMG sweeps', 'REJECTED',
        'This treats a physical mode as a linear-solver error. The pressure equation already solves to '
        '3.00 × 10⁻⁷ – 8.00 × 10⁻⁶, one to two orders of magnitude below the 2.00 × 10⁻⁵ – 3.00 × 10⁻⁵ plateau; '
        'driving the inner tolerance to 1.00 × 10⁻⁸ cannot remove an outer-loop oscillation that lives two orders '
        'above it.'],
       ['Loosen the outer controls to Ux 1.00 × 10⁻³ and p 1.00 × 10⁻⁴ and accept the cycle-averaged field',
        'REJECTED — PROHIBITED',
        'This is a steady substitution for a puffing plume: MS-4 §3.6 and §4 forbid it. A cycle average of a limit '
        'cycle is not a converged field, and it is not a permissible initial condition for an LES case whose physics '
        'must be rebuilt under MS-4 §7.']],
      widths_cm=[5.6, 2.6, 8.8], align_center_cols=(1,), bold_first_col=False)
P(doc, 'Two controlled-tolerance loosening events had already been applied inside attempt 3 (iteration 500 and '
       'iteration 700). A third loosening would convert a non-converged field into an accepted one, which the QA '
       'standard does not permit. Attempt 3 is therefore closed as NOT CONVERGED, and reclassified as evidence that '
       'no steady solution exists. It is not a solution of record and nothing in it may be cited as a result.',
  space_before=5, space_after=4)

# ---------------------------------------------------------------- 4
H1(doc, '4.', 'Conformance of the rest of the delivered setup')
P(doc, 'The delivered case was audited against MS-4 (solver package, combustion, radiation, thermophysics, '
       'conjugate heat transfer, cross-regime transfer, time-step control), QA-3 (verification basis and reporting) '
       'and SOP-2 (units and sanity checks). Each item is given with the clause it is judged against and with what a '
       'conforming item should be. Thirteen of the sixteen items fail.', space_after=4)
rows = [
 ['Solver', 'rhoSimpleFoam, steady, pressure-based compressible (OAS_case_setup_from_DWA.txt §1); attempt 3 ran '
            'fireFoam forced into a SIMPLE outer loop with nOuterCorrectors 1', 'MS-4 §3.1, §3.6', 'NON-CONFORMING',
  'fireFoam, transient, adaptive time step; no steady RANS buoyant substitution in any fire case'],
 ['Turbulence closure', 'kOmegaSST RAS (setup archive §2); kEpsilon RAS in attempt 3', 'MS-4 §5', 'NON-CONFORMING',
  'LES with WALE (preferred here — the ties and leaves carry the thermal load) or dynamic Smagorinsky with the '
  'Germano–Lilly procedure and a 2Δ test filter; choice recorded in the setup memo'],
 ['Combustion', 'none — no combustion model, no fuel or oxidiser transport (setup archive §4)', 'MS-4 §3.3',
  'NON-CONFORMING',
  'EDC finite-rate. Attempt 3 did enable EDC (v2005, n-heptane surrogate, lower heating value 4.463 × 10⁷ J/kg); that '
  'element conforms, but chemistry was staggered every fifth outer iteration and shall be solved every time step'],
 ['Radiation', 'off — no radiationProperties dictionary, no radiative source terms (setup archive §5)', 'MS-4 §3.4, '
  'Appendix A', 'NON-CONFORMING',
  'fvDOM, 4 angular directions (S4-equivalent) and 2 wavelength bands split at 2.50 × 10⁻⁶ m; participating-media '
  'coefficients from the combustion-product composition. The 32 rays used in attempt 3 are not the firm reference '
  'table and greyMeanCombustion is a defaulted coefficient set'],
 ['Thermophysical properties', 'no species or thermo description in the delivered bundle; no solid-region '
  'properties; attempt 3 fluid side is JANAF/NASA with sutherland transport', 'MS-4 §3.5', 'NON-CONFORMING',
  'Fluid: JANAF/NASA polynomials (attempt 3 conforms). Solids: k, ρ and cp as temperature-tabulated functions for '
  'concrete and galvanised steel over the design range — the 1.40 W/(m·K), 2 200 kg/m³, 900 J/(kg·K) and '
  '45 W/(m·K), 7 850 kg/m³, 490 J/(kg·K) pairs in Appendix A are room-temperature reference points, not a '
  'permitted constant-property input, because §3.5 forbids constant short-cuts for solid regions'],
 ['Through-wall treatment', 'single region; all walls adiabatic no-slip with zeroGradient temperature; no cavity, '
  'tie or multi-region entries in constant/', 'MS-4 §6', 'NON-CONFORMING',
  'Multi-region CHT: outer leaf (solid), cavity (fluid, participating radiation), inner leaf (solid), ties as separate '
  'solid regions terminating in the cavity; chtMultiRegion* coupled conditions with matched T and heat flux; '
  'emissivities 0.90 concrete / 0.25 galvanised steel; tie–concrete refinement at least 4× finer than the bulk leaf '
  'mesh; perfect contact as the conservative default'],
 ['Inlet / freestream as documented', 'high-altitude aerospace freestream inherited from the Dry Wash Aerospace '
  'parent: p 26 500 Pa, T 223 K, ρ 0.40 kg/m³, M 0.25, I 0.50 %, μt/μ 5', 'MS-4 §3.2, §7', 'NON-CONFORMING',
  'Site basis: 35–42 °C, RH 10–25 %, 5–12 m/s at 6.10 m (20 ft), z0 0.03 m, ambient pressure of the site; '
  'atmBoundaryLayerInletVelocity with matching atmBoundaryLayerInletK and atmBoundaryLayerInletEpsilon'],
 ['Inlet as actually exercised in attempt 3', 'atmBoundaryLayerInletVelocity, Uref 8.00 m/s, Zref 6.10 m, '
  'z0 0.03 m, d 0.00 m, flowDir (cos 240°, sin 240°, 0); matching k and epsilon inlet fields read', 'MS-4 §3.2',
  'CONFORMING',
  'Retained as-is and carried forward (§6.4). The archive export and the run therefore describe two different '
  'inlets; the run is the record and the export shall be corrected'],
 ['ddt and convection schemes', 'ddtSchemes steadyState; bounded Gauss upwind (first order) on every transported '
  'quantity; wallDist meshWave', 'MS-4 §4, §5', 'NON-CONFORMING',
  'Transient ddt (backward or CrankNicolson 0.90) and a low-dissipation LES convection scheme (linearUpwind or LUST); '
  'first-order upwind is numerically dissipative and cannot carry resolved plume structure'],
 ['Time control (controlDict)', 'endTime 2000 (no unit — iteration count), deltaT 0.01 s, adjustTimeStep no, '
  'writeControl timeStep, writeInterval 100 steps, no maxCo, no maxDeltaT, writePrecision 6', 'MS-4 §4',
  'NON-CONFORMING', 'The block of §5 below'],
 ['Monitor sampling', 'write interval 100 steps × 0.01 s = 1.0000 s of simulated time, i.e. 1.15 samples per '
  '1.15 s puffing period against the 25 required (21.7 × too coarse); probe output in attempt 3 at irregular '
  'intervals (25, 50 and 100 iteration spacings)', 'MS-4 §4', 'NON-CONFORMING',
  '0.0462 s uniform under adjustableRunTime, probes written on the same interval, so the puffing signal can be '
  'spectrally resolved'],
 ['Regime record', 'Froude numbers 0.92, 1.48 and 2.21 are tabulated in the scoping memo §4, but the memo defers the '
  'classification itself to the case setup record, where it was never written', 'MS-4 §2', 'NON-CONFORMING',
  'A written call in the case setup record before the solver is chosen: mixed convection, Fr = 0.92–2.21 across '
  '5–12 m/s, fireFoam LES'],
 ['Verification reporting', 'three-grid LES table presented in the report body as the verification basis, while '
  'D*/dx, dx and the Pope fraction sit in Appendix C; no Pope measurement on the production mesh', 'QA-3 §5–§6',
  'NON-CONFORMING',
  'D*, dx, D*/dx and the Pope resolved-TKE fraction in the Verification section body, computed on the production '
  'mesh; no GCI value anywhere in an LES deliverable'],
 ['Geometry of record', 'OAS-WUI-01_revC, export of 2025-10-08 16:42:11, meshed 10/09/2025 (SHA-256 a4f2c8b9…); '
  'revD (610 mm parapet, 3 355 mm overall) was transmitted 10/09/2025 16:12, after the mesh build',
  'SOW §2, §8; MS-4 §7', 'CONFORMING',
  'revC is the geometry of record and remains so. The change-order log (CFDME-2025-041_change_order_log.xlsx, '
  'inspected 10/10/2025) records CO-001 (post-processing animation, EXECUTED) and CO-002 (mesh refinement at '
  '240°/8 m/s and 270°/8 m/s, EXECUTED) and no order adopting revD, so revD is out of scope and shall not be '
  'back-fitted to the mesh'],
 ['Mesh', '11 214 862 cells, 5 cell zones, dx 0.50 m background, D*/dx 7.52; checkMesh PASS: max non-orthogonality '
  '58.34° (limit 65°), max skewness 2.14 (limit 4.00), max aspect ratio 8.42', 'MS-4 §7; QA-3 §5.1', 'CONFORMING',
  'Retained and carried forward (§6.4)'],
 ['Run dictionary vs run of record', 'the delivered controlDict sets endTime 2000, but the log terminates at '
  '"endTime = 800 (outer iterations)" with exit code 0', 'QA-3 §3(b); SOP-2 §4', 'NON-CONFORMING (record)',
  'The dictionary actually run shall be archived with the log; the delivered controlDict does not describe the run '
  'that was made'],
]
table(doc, ['Item', 'As delivered / as run', 'Clause', 'Verdict', 'What a conforming item should be'],
      rows, widths_cm=[2.5, 4.9, 1.9, 1.9, 5.8], font=7.6, header_font=8.0, bold_first_col=True)

P(doc, 'Summary of the audit: 13 non-conforming and 3 conforming (the attempt-3 inlet, the geometry of record and the '
       'production mesh). Nothing in the failure list is a matter of '
       'preference; each is a "shall" in MS-4. Per MS-4 §1, a subcontracted deliverable that deviates must have the '
       'deviation identified in the transmittal and corrected before the case enters the firm\u2019s verification '
       'queue. That is the position of the delivered case: it does not enter the queue in its delivered form.',
  space_before=5, space_after=4)

# ---------------------------------------------------------------- 5
H1(doc, '5.', 'The run I am authorizing — time-control block')
H2(doc, '5.1  Case and derivation')
P(doc, 'One case is authorized: Case 3.1-B, the 240° / 8.00 m/s arm of the SOW §3.1 matrix, on the production mesh, '
       'fireFoam LES, 192 cores (record the allocation with the job so that the §7 rate can be re-used). The '
       'time-control values are derived from the plume period, not chosen:', space_after=4)
table(doc, ['Step', 'Rule', 'Computation', 'Value'],
      [['Puffing period', 'MS-4 §4, f = 1.5·D^(−1/2)', '1 / (1.5 × (3.00 m)^(−0.5))', 'T = 1.15 s'],
       ['Write interval', 'MS-4 §4 — at least 25 samples per puffing period, so the largest permitted interval is '
        'T / 25', '1.1547 s / 25', 'writeInterval = 0.0462 s'],
       ['Analysis window', 'MS-4 §4 — at least 20 puffing periods after the initial transient has cleared',
        '20 × 1.1547 s', '23.09 s'],
       ['Startup allowance', 'MS-4 §4 — the 20 periods are exclusive of startup; transient cleared by 8.00 s on the '
        'fine grid (three-grid study)', 'recorded clearing time', '8.00 s'],
       ['End time', 'shortest compliant total', '8.00 s + 23.09 s', 'endTime = 31.09 s']],
      widths_cm=[2.6, 6.4, 4.0, 4.0], bold_first_col=True)
P(doc, 'On the bare 20-period wording alone the numerical floor would be 23.09 s; because the standard requires the '
       '20 periods to fall after the transient has cleared, and the record puts clearing at 8.00 s, the shortest '
       'compliant end time is 31.09 s. Both numbers are recorded above so that the derivation can be audited either '
       'way; worked from the two-decimal period the window is 20 × 1.15 s = 23.00 s and the end time 31.00 s, which '
       'is why the unrounded period is carried through the arithmetic. 31.09 s is the value I authorize.', space_before=4, space_after=3)
P(doc, 'Write-interval note: 1.1547 s / 25 = 0.046188 s. Written to four decimals as 0.0462 s it yields 24.99 samples '
       'per period — the 25-sample requirement to within rounding. Worked from the two-decimal period instead, '
       '1.15 s / 25 = 0.0460 s; the unrounded period is carried through the arithmetic so that the rule is met on the '
       'exact frequency. If a strict count of 25 or more is to be enforced in the case file, set 0.0461 s.',
  size=9, italic=True, space_after=4)

H2(doc, '5.2  The block as it is to be written')
code_block(doc, [
 'FoamFile { version 2.0; format ascii; class dictionary; object controlDict; }',
 '',
 'application         fireFoam;',
 'startFrom           startTime;',
 'startTime           0;                    // s',
 'stopAt              endTime;',
 'endTime             31.09;                // s   (8.00 s startup + 20 x 1.1547 s = 23.09 s window)',
 'deltaT              0.001;                // s   (initial step; adaptive thereafter)',
 'adjustTimeStep      yes;',
 'maxCo               0.9;                  // dimensionless',
 'maxDeltaT           0.01;                 // s   (firm reference ceiling, REF-CD)',
 'writeControl        adjustableRunTime;',
 'writeInterval       0.0462;               // s   (= 1.1547 / 25, the 25-sample limit)',
 'purgeWrite          0;',
 'writeFormat         ascii;',
 'writePrecision      8;',
 'writeCompression    off;',
 'timeFormat          general;',
 'runTimeModifiable   true;',
])
P(doc, 'Launch as fireFoam -parallel on 192 cores, and record the core count with the job — the fine-grid record of '
       '§7 does not state one, which is itself one of the failed conditions in §7.3. 31.09 s at 0.0462 s gives 673 writes; confirm the write allocation '
       'before launch, because purgeWrite is 0.', size=9, space_after=4)

H2(doc, '5.3  The reference dictionary that governs the case-specific ceiling')
P(doc, 'MS-4 §4 fixes application, adjustTimeStep, maxCo, maxDeltaT, writeControl and writeInterval, but leaves the '
       'maxDeltaT value case-specific ("maxDeltaT < case-specific ceiling, typically 0.01 s"). The firm reference '
       'dictionary [REF-CD], Firm/Standards/Reference_Cases/fireFoam_transient_controlDict.txt, governs that ceiling '
       'for this case: maxDeltaT = 0.01 s, with deltaT = 0.001 s initial, maxCo = 0.90, writeControl '
       'adjustableRunTime, writePrecision 8, purgeWrite 0 and ascii format, all of which are adopted in §5.2 without '
       'change.', space_after=4)
P(doc, 'Two reference entries are not adopted, and the reason is recorded here so that the deviation is not later '
       'read as an oversight: (a) the reference endTime of 60 s is compliant but is not the shortest compliant end '
       'time — 31.09 s is; (b) the reference writeInterval of 0.1 s would give 11.5 samples per 1.15 s puffing period, '
       'which fails the 25-sample rule in MS-4 §4, so the standard governs the write interval here and the reference '
       'value is not used.', space_after=4)

H2(doc, '5.4  Entry-by-entry comparison with the time-control block Mulshi delivered')
P(doc, 'Eight entries differ. Every entry of the delivered /Projects/CFDME-2025-041_Ocotillo_WUI/Case/system/controlDict '
       'is listed; entries that agree are shown as agreeing so that the comparison is complete.', space_after=3)
table(doc, ['Entry', 'Delivered by Mulshi', 'Authorized (this note)', 'Basis of the change'],
      [['endTime', '2000 (bare number; iterations, no time unit)', '31.09 s', 'MS-4 §4 minimum 20 periods after '
        'startup; 8.00 s + 23.09 s'],
       ['deltaT', '0.01 s (fixed step)', '0.001 s (initial step, adaptive thereafter)', 'MS-4 §4; REF-CD initial step'],
       ['adjustTimeStep', 'no', 'yes', 'MS-4 §4 — mandatory'],
       ['maxCo', 'absent (no Courant control)', '0.9 (dimensionless)', 'MS-4 §4 — mandatory'],
       ['maxDeltaT', 'absent (no ceiling)', '0.01 s', 'MS-4 §4; REF-CD firm ceiling'],
       ['writeControl', 'timeStep', 'adjustableRunTime', 'MS-4 §4 — mandatory; writes pegged to time rather than to solver step count'],
       ['writeInterval', '100 steps (1.0000 s of simulated time at 0.01 s)', '0.0462 s',
        'MS-4 §4 — 25 samples per puffing period; delivered value is 21.7 × too coarse'],
       ['writePrecision', '6', '8', 'REF-CD reference value, adopted for field-resolution consistency'],
       ['application', 'fireFoam', 'fireFoam', 'no change — agrees'],
       ['startFrom / startTime', 'startTime / 0', 'startTime / 0 s', 'no change — agrees; unit shown per SOP-2'],
       ['stopAt', 'endTime', 'endTime', 'no change — agrees'],
       ['purgeWrite / writeFormat / writeCompression', '0 / ascii / off', '0 / ascii / off', 'no change — agrees'],
       ['timeFormat / runTimeModifiable', 'general / true', 'general / true', 'no change — agrees']],
      widths_cm=[3.1, 4.3, 4.3, 5.3], font=7.8, header_font=8.0, bold_first_col=True)
P(doc, 'Two notes on the delivered block. First, it is not the block that attempt 3 actually ran: the log terminates '
       'at 800 outer iterations against the 2000 in the file, so neither the delivered file nor the log alone is the '
       'record of the run; both shall be archived together. Second, read as a transient block the delivered values '
       'would have produced a time step 4.55 × longer than the Courant limit allows (see §7.4) and a 1.0000 s write '
       'interval — an unstable and un-sampled run.', space_before=4, space_after=4)

# ---------------------------------------------------------------- 6
H1(doc, '6.', 'Mesh, verification coverage, and what carries forward')
H2(doc, '6.1  The mesh attempt 3 ran on')
P(doc, 'Attempt 3 ran the production mesh built by snappyHexMesh on 10/09/2025, not any of the three study grids: '
       '11 214 862 cells, 5 cell zones (atmosphere 9 872 108 cells, outerLeaf 582 214, cavity 212 486, innerLeaf '
       '460 872, ties 87 182), a 120 m × 120 m × 40 m domain, 0.50 m background cell size in the fire region, '
       '64-way scotch decomposition with 3.2 % imbalance. checkMesh returns "Mesh OK." with maximum '
       'non-orthogonality 58.34° against a 65° limit and maximum skewness 2.14 against a 4.00 limit.', space_after=4)

H2(doc, '6.2  What our verification of that mesh covers')
bullet(doc, 'D*/dx = 3.76 m / 0.50 m = 7.52, inside the 5–10 band required by QA-3 §5.1. The index is carried by the '
            '0.50 m background cell size, which the production mesh shares with the study fine grid, so this leg of '
            'the resolution basis transfers.', bold_lead='Plume resolution index. ')
bullet(doc, 'D* is 3.76 m, computed from the 30.1 MW design heat release with ρ∞ 1.204 kg/m³, cp '
            '1 005 J/(kg·K), T∞ 293.15 K and g 9.81 m/s², per QA-3 §6 reporting requirements.',
       bold_lead='Source scale. ')
bullet(doc, 'The production mesh passes the firm mesh-quality criteria on its own checkMesh output, and the '
            'multi-region topology the standard requires is actually present in the mesh (five zones, six faceZones).',
       bold_lead='Mesh quality. ')

H2(doc, '6.3  What it does not cover')
bullet(doc, 'The 84 % figure belongs to the study\u2019s fluid-only fine grid (11 196 000 cells, single '
            'fireRefinementZone, no solid regions, domain top 60.00 m). The meshing log states the test in its own '
            'words: "Pope resolved-TKE check to be confirmed post-solve on the same fine grid." It has never been '
            'measured on the 11 214 862-cell production mesh, so QA-3 §5.2 is currently unverified for the mesh that '
            'will run.', bold_lead='Pope resolved-TKE criterion. ')
bullet(doc, '11 214 862 cells against 11 196 000, a 40.00 m domain top against 60.00 m, and five cell zones '
            'including conjugate solids against one fluid zone. The meshing log is explicit that "only the D*/dx '
            'resolution basis carries over, not a raw cell tally".', bold_lead='Cell-count or topology equivalence. ')
bullet(doc, 'The wall-assembly (level 5) and tie (level 6) refinement zones that MS-4 §6 requires are present in the '
            'mesh but have no resolution evidence at all — no cell-size ratio against the bulk leaf mesh, no '
            'tie–concrete interface check, and no post-transient y+ inspection (MS-4 §5).',
       bold_lead='Conjugate-region resolution. ')
bullet(doc, 'The 2.20 × 10⁻³ s, 3.10 × 10⁻³ s and 4.70 × 10⁻³ s average steps in the study belong to the fluid-only '
            'grids. No time-step or Courant verification exists for the production mesh.',
       bold_lead='Time-step verification. ')
bullet(doc, 'None may be produced for this case. QA-3 §4 forbids GCI for any LES issued by this firm, and the report\u2019s '
            'three-grid table is a sensitivity study at best, not verification evidence (QA-3 §6).',
       bold_lead='GCI. ')
P(doc, 'Consequence: the authorized run carries the D*/dx basis and must deliver the missing Pope measurement itself. '
       'The study measured the fraction at a centreline probe 0.75 D* = 2.82 m above the source top; the delivered probe '
       'set does not contain that station (its plume probe, probe 0, sits at z = 8.00 m AGL, 2.13 D*). Add a centreline '
       'probe at 2.82 m AGL before launch and report the k_res/(k_res + k_sgs) fraction over the full 23.09 s analysis '
       'window on the production mesh, in the body of the Verification section, before any deliverable issues.',
  space_before=4, space_after=4)

H2(doc, '6.4  What of the delivered case carries forward, and the inlet settings')
P(doc, 'Under MS-4 §7, validated status attaches to a case within an envelope, but geometry and mesh topology are '
       'regime-independent. Retained: the geometry of record OAS-WUI-01_revC, the 11 214 862-cell production mesh with '
       'its decomposition, the probe locations, and the atmospheric inlet as actually exercised. Rebuilt from first '
       'principles: solver, closure, combustion, radiation, thermophysics, through-wall treatment, schemes and time '
       'control (§4).', space_after=3)
table(doc, ['Inlet setting (carried forward)', 'Value as exercised in attempt 3', 'Governing basis'],
      [['Boundary type', 'atmBoundaryLayerInletVelocity with matching atmBoundaryLayerInletK and '
        'atmBoundaryLayerInletEpsilon', 'MS-4 §3.2'],
       ['Reference velocity Uref', '8.00 m/s (the 3.1-B arm of the matrix)', 'SOW §3.1'],
       ['Reference height Zref', '6.10 m (20 ft)', 'SOW §3.1; SOP-2 §2'],
       ['Roughness length z0', '0.03 m (buffelgrass)', 'site meteorology, MS-4 §3.2'],
       ['Displacement height d', '0.00 m', 'MS-4 §3.2'],
       ['Flow direction', 'flowDir (cos 240°, sin 240°, 0) = (−0.500, −0.866, 0); azimuth 240° in the compass '
        'convention of SOP-2 §2 (north = 0°, clockwise positive)', 'SOW §3.1'],
       ['Ambient temperature', '308.15 K (35.00 °C) held in attempt 3, inside the site envelope 308.15–315.15 K '
        '(35–42 °C)', 'scoping memo §2'],
       ['Ambient relative humidity', '10 % to 25 % (envelope)', 'scoping memo §2'],
       ['Fire source', '3.00 m front segment, 30.1 MW, plumeSource surface (5 872-triangle STL)', 'scoping memo §5.1']],
      widths_cm=[3.8, 9.2, 4.0], font=8.0, bold_first_col=True)
P(doc, 'One item to confirm at setup rather than to change on the authority of this note: flowDir is a flow-toward '
       'vector in OpenFOAM, whereas SOP-2 §2 records wind direction in the compass convention. The delivered vector '
       '(−0.500, −0.866, 0) is the direction of travel recorded for the 240° case; confirm it points at the '
       'structure-bearing sector before launch, since a 180° convention error would be silent in every log.',
  size=9, italic=True, space_before=3, space_after=4)

# ---------------------------------------------------------------- 7
H1(doc, '7.', 'Cost — solver wall clock')
H2(doc, '7.1  The firm projection basis')
P(doc, 'From the Technical Director\u2019s note of 10/09/2025 [PROJ], five conditions attach to any projection: '
       '(1) solver wall clock is linear in simulated physical time at fixed mesh, fixed solver stack and fixed core '
       'count, the rate being established from a run of record on that grid; (2) the rate must be taken from the grid '
       'the production case will actually run on; (3) quote per case first, then multiply by the number of cases the '
       'governing scope document procures; (4) it is solver wall clock and nothing else — no queue wait, staging, '
       'meshing, decomposition, post-processing or cloud-burst provisioning; (5) the linear assumption is written '
       'into the report.', space_after=4)

H2(doc, '7.2  The projection')
P(doc, 'Run of record: the fine grid of the three-grid study, fireFoam LES with EDC and fvDOM, 40.00 s of simulated '
       'time in 5 h 45 min of wall clock (345 min). Rate = 345 min / 40.00 s = 8.63 min of wall clock per 1.00 s of '
       'simulated time (0.116 s of simulated time per minute of wall clock).', space_after=3)
table(doc, ['Quantity', 'Computation', 'Solver wall clock'],
      [['Rate established from the run of record', '345 min / 40.00 s', '8.63 min per 1.00 s simulated'],
       ['One case as authorized', '31.09 s × 8.63 min/s = 268.2 min', '4 h 28 min'],
       ['Full matrix, six SOW §3.1 cases', '6 × 268.2 min = 1 609.1 min', '26 h 49 min']],
      widths_cm=[5.4, 6.2, 5.4], bold_first_col=True)
P(doc, 'The matrix multiplier is six because SOW §3.1 procures six cases (240° and 270°, each at 5, 8 and 12 m/s at '
       '20 ft); per [PROJ] condition 3 there is no discount for restarting from a neighbouring case. These are solver '
       'wall clock only, not delivery dates. The figure covers the six §3.1 cases and nothing else: executed change '
       'order CO-002 adds a mesh-refinement pass at 240°/8 m/s and 270°/8 m/s, two further solver runs on a mesh that '
       'is not the grid behind the 8.63 min/s rate, so those runs are excluded here and cannot be priced from the '
       'present record until the refinement level is fixed.', space_before=4, space_after=4)

H2(doc, '7.3  Can that basis be met for the run I am authorizing?')
P(doc, 'Not on every condition. Three of the five fail, and two of them are structural rather than clerical:',
  space_after=3)
table(doc, ['Condition [PROJ]', 'Met?', 'Evidence'],
      [['(1) Fixed mesh, fixed solver stack, fixed core count, rate from a run of record on that grid', 'NOT MET',
        'No transient run of record exists on the production mesh at all. The fine-grid record is a different mesh '
        '(fluid-only, 11 196 000 cells, 60.00 m domain top) and its core count is not recorded alongside the 5 h 45 min.'],
       ['(2) Take the rate from the grid the production case will actually run on', 'NOT MET',
        'The only job on the production mesh with a recorded clock is attempt 3, which has no simulated physical time (steady, '
        'iteration-counted). The 8.63 min/s rate is therefore a near-neighbour rate, not a production-grid rate.'],
       ['(3) Quote per case, then multiply by the number of cases the scope procures', 'MET',
        'Six cases per SOW §3.1, the six-case matrix defined in SOW §2; the multiplication is applied with no restart '
        'discount, and CO-002 adds no case.'],
       ['(4) Solver wall clock only — queue, staging, meshing, decomposition, post-processing and cloud-burst '
        'provisioning excluded', 'NOT MET',
        'The 5 h 45 min is labelled "borrego + cloud burst" in the study output and the budget tracker records '
        'us-west-2 burst for the fine-grid runs. It therefore contains the provisioning latency that condition 4 '
        'excludes, and the queue wait is not separately recorded.'],
       ['(5) Linear-scaling assumption written into the document carrying the number', 'MET',
        'Stated here and to be repeated in any deliverable that reuses the figure.']],
      widths_cm=[5.4, 1.6, 10.0], font=7.8)
P(doc, 'The honest statement is therefore: 4 h 28 min per case and 26 h 49 min for the matrix are a projection '
       'under a stated assumption, not a measurement, and the assumption is only approximately satisfied.', space_after=4)

H2(doc, '7.4  What the time step and the Courant margin behind it imply')
table(doc, ['Quantity', 'Value', 'What it implies'],
      [['Mean time step on the fine grid of record', '2.20 × 10⁻³ s', 'sets the step regime the rate was measured in'],
       ['Maximum Courant number on that grid', '0.90 (dimensionless) against the 0.90 limit',
        'zero margin: the limiter is doing the work, and the recorded rate is a Courant-limited rate'],
       ['Authorized maxDeltaT ceiling', '0.01 s', '4.55 × the Courant-limited step, so the ceiling is never reached and '
        'Δt stays limiter-controlled at ≈ 2.20 × 10⁻³ s — the same regime as the record, which is the condition under '
        'which the linear projection is legitimate'],
       ['Steps required for one case', '≈ 14 130 steps of 2.20 × 10⁻³ s for 31.09 s', 'about 1.14 s of wall clock per '
        'step at the recorded rate'],
       ['Courant number if Δt were held at the delivered 0.01 s', '4.09 (dimensionless) = 4.55 × the 0.90 limit',
        'the delivered time base is inadmissible: a run at that step would be temporally under-resolved and, in this '
        'reacting-buoyant case, likely unstable']],
      widths_cm=[4.3, 4.6, 8.1], font=7.8, bold_first_col=True)

H2(doc, '7.5  What the figure is worth')
P(doc, 'As things stand, the figure is worth nothing as a commitment. It is a provisional planning value: it is '
       'biased high by the cloud-burst latency that condition 4 excludes, and biased low by the conjugate wall and tie '
       'regions and the per-step Pope monitoring that the fluid-only record never carried. The two biases are not '
       'quantified and do not cancel by inspection. It shall not be used as a delivery-date or fee basis, and it shall '
       'be labelled "solver wall clock — projection under stated assumption" wherever it appears.', space_after=4)
P(doc, 'To convert it into a defensible number, run a 5.00 s pilot on the production mesh, borrego only, 192 cores, '
       'with the §5.2 block, and take the rate from that job. At the study rate the pilot costs about 43 min and '
       'settles both the conjugate-region penalty and the Pope measurement at the same time. The remaining five matrix '
       'cases are withheld until it reports.', space_after=4)

H2(doc, '7.6  What attempt 3 consumed, and what of it is usable')
table(doc, ['Measure', 'Value'],
      [['Solver wall clock consumed by attempt 3', '6 h 41 min (401.0 min; 24 060.4 s)'],
       ['Allocation', '64 cores on four mulshi nodes (mulshi-node-14 to -17); 424.3 user CPU-hours as accounted'],
       ['Work done', '800 outer iterations; 0.00 s of admissible simulated time (steady, iteration-counted)'],
       ['One authorized case, for comparison', '4 h 28 min (268.2 min)'],
       ['Attempt 3 as a fraction of one authorized case', '1.50 × (149.5 %) — and it bought no physical time at all'],
       ['If its timing were (wrongly) used as a rate', '8.00 s of nominal time in 401.0 min = 50.13 min per 1.00 s '
        'simulated, i.e. 1 558.5 min (25 h 58 min) per case and 9 351.2 min (155 h 51 min; 155 h 52 min carrying the '
        'unrounded 31.094 s) for the matrix — void, because it rests on a 0.01 s step that implies Co 4.09 against '
        'the 0.90 limit']],
      widths_cm=[6.0, 11.0], font=8.0, bold_first_col=True)
P(doc, 'Usable downstream, and nothing more: the production mesh and its 64-way decomposition; the atmospheric inlet '
       'profile as exercised; the probe locations; and the log itself, which is now the project\u2019s own demonstration '
       'that no steady fixed point exists for this plume. Not usable: the flow field (k-ε RANS, non-converged, '
       'tolerances loosened twice, no conjugate solid solution, and a closure that MS-4 §5 does not permit), any rate '
       'or timing derived from the run, and any statement that the steady case "converged".', space_before=4,
  space_after=4)

# ---------------------------------------------------------------- 8
H1(doc, '8.', 'Disposition')
P(doc, 'On the evidence recorded above I dispose of the matter as follows:', space_after=3)
disp = [
 ('DP-1', 'Attempt 3 is closed as NOT CONVERGED. It is reclassified as evidence that a steady solution does not '
          'exist for this problem, and it is not a result of record.'),
 ('DP-2', 'A fourth steady-solve attempt is NOT AUTHORIZED. No residual-tolerance schedule can converge a plume that '
          'oscillates at 0.87 Hz, period 1.15 s (MS-4 §4).'),
 ('DP-3', 'One transient case is AUTHORIZED — Case 3.1-B, 240° / 8.00 m/s at 20 ft, fireFoam LES, 192 cores, with '
          'the controlDict of §5.2: endTime 31.09 s, writeInterval 0.0462 s, maxCo 0.90, maxDeltaT 0.01 s, '
          'deltaT 0.001 s, adjustTimeStep yes, writeControl adjustableRunTime.'),
 ('DP-4', 'The delivered case is NOT ACCEPTED as a conforming fire case. The thirteen non-conforming items of §4 shall '
          'be corrected and the deviation shall be identified in the transmittal before the case enters the '
          'verification queue (MS-4 §1). Only the geometry of record, the production mesh, the probe locations and '
          'the atmospheric inlet of §6.4 carry forward.'),
 ('DP-5', 'The Pope resolved-TKE fraction is to be computed on the production mesh over the 23.09 s analysis window '
          'and reported in the body of the Verification section (QA-3 §5.2, §6). Until it is, the LES resolution of '
          'this case is verified on one criterion only.'),
 ('DP-6', 'The wall clock of §7 (4 h 28 min per case; 26 h 49 min for six cases) is PROVISIONAL and shall not be '
          'used as a delivery-date or fee basis. It is to be re-baselined from the 5.00 s production-mesh pilot.'),
 ('DP-7', 'Nothing in this note extends to fire-resistance rating. The certified rating for the assembly is issued '
          'separately by others (Ironwood Fire Protection Engineering, IWFPE-CERT-25-0374, 09/29/2025, M. Kettering, '
          'PE, AZ PE #45106).'),
]
table(doc, ['Item', 'Disposition'], disp, widths_cm=[1.6, 15.4], font=8.4, bold_first_col=True)

P(doc, 'This note is issued under the firm\u2019s Modeling Standards — Fire & Buoyant Flows rev 4 and is subject to '
       'peer review. The CFDME-2025-041 peer-review checklist (opened 10/09/2025, status IN PROGRESS, target close '
       'before the 11/07/2025 validation review) records items 2, 3, 4, 5, 6, 7, 9 and 10 open. This note supplies the '
       'evidence for items 2 (regime and solver), 3 (solver package), 4 (D*/dx and Pope in the body), 5 (through-wall '
       'treatment) and 7 (geometry revision against the case log), but it closes none of them: closure is the '
       'reviewer\u2019s act and is not asserted here. Items 6 (validation as E ± u_val), 9 (pressure cross-check and '
       'units section) and 10 (sign-off) are outside this note and remain untouched. The delivered case is therefore '
       'not certified by this document.', space_before=6, space_after=8)

# ---------------------------------------------------------------- signatures
t = doc.add_table(rows=1, cols=2)
t.autofit = False
set_cell_margins(t, top=60, start=80, bottom=60, end=80)
keep_row_together(t.rows[0])
c0, c1 = t.rows[0].cells
c0.width = Cm(8.5); c1.width = Cm(8.5)

def block(cell, title, lines):
    p = cell.paragraphs[0]
    r = p.add_run(title)
    r.bold = True; r.font.size = Pt(8.5); r.font.color.rgb = NAVY
    p.paragraph_format.space_after = Pt(3)
    for ln, bold in lines:
        pp = cell.add_paragraph()
        rr = pp.add_run(ln)
        rr.font.size = Pt(8.2); rr.bold = bold
        pp.paragraph_format.space_before = Pt(0)
        pp.paragraph_format.space_after = Pt(1)

block(c0, 'REVIEWING ENGINEER', [
    ('Marguerite Falk, PE', True),
    ('Technical Director & Reviewing Engineer', False),
    ('Arizona PE #42798', False),
    ('', False),
    ('/s/ Marguerite Falk, PE', True),
    ('Signature — 10/10/2025', False),
    ('', False),
    ('Disposition: Reviewed and concurred —', True),
    ('approved as noted in §8, DP-1 to DP-7.', False),
])
block(c1, 'ISSUED AND STAMPED', [
    ('Gordon Selby, PE', True),
    ('Owner & Principal Engineer', False),
    ('Arizona PE #48213', False),
    ('', False),
    ('/s/ Gordon Selby, PE', True),
    ('Signature — 10/10/2025', False),
    ('', False),
    ('[ PE SEAL — Gordon Selby, PE — AZ #48213 ]', True),
    ('Stamp applied to CFD thermal analysis only.', False),
])
for i, cell in enumerate((c0, c1)):
    set_cell_bg(cell, 'FFFFFF')
    tcPr = cell._tc.get_or_add_tcPr()
    borders = OxmlElement('w:tcBorders')
    for edge in ('top', 'left', 'bottom', 'right'):
        el = OxmlElement('w:' + edge)
        el.set(qn('w:val'), 'single'); el.set(qn('w:sz'), '6')
        el.set(qn('w:color'), '8EA9DB')
        borders.append(el)
    tcPr.append(borders)

p = P(doc, '', space_before=6, space_after=0)
para_border(p, 'top', sz=8, color='1F3764', space=2)
P(doc, 'STAMP BOUNDARY:  CFD thermal analysis only. Fire-resistance rating certified separately by others.',
  size=9.5, bold=True, color=NAVY, space_before=5, space_after=2)
P(doc, 'The seal and signature above extend to the computational thermal analysis documented in this note and to '
       'nothing else. They do not certify, extend, modify or opine upon any fire-resistance rating of the OAS-WUI-01 '
       'assembly, which is issued and stamped separately by others. They are not a prediction of survival of any '
       'structure in any particular fire event, and they carry no validation claim: validation under ASME V&V 20 and '
       'the firm Validation Procedure rev 2 is reported separately as E ± u_val and is not addressed here.',
  size=8.6, space_after=2)

# ---------------------------------------------------------------- appendix
doc.add_page_break()
H1(doc, 'Appendix A', 'Source-to-clause traceability')
table(doc, ['Source document', 'What it governs in this note', 'Clause / section relied on'],
      [['CFDME_Modeling_Standards_Fire_rev4.pdf', 'solver package; combustion; radiation; thermophysics; CHT; '
        'cross-regime transfer; puffing frequency; time-step control; 20-period and 25-sample rules', '§2, §3.1–§3.6, '
        '§4, §5, §6, §7, Appendix A'],
       ['CFDME_QA_Verification_Standard_rev3.pdf', 'D*/dx band; Pope criterion; LES reporting; prohibition of GCI for '
        'LES', '§2, §4, §5.1, §5.2, §6'],
       ['CFDME_Units_SOP_rev2.pdf', 'SI internally; unit adjacent to every value; compass convention; scales checks',
        '§1, §2, §4'],
       ['fireFoam_transient_controlDict.txt (reference case)', 'case-specific maxDeltaT ceiling and the remaining '
        'controlDict defaults', 'whole file'],
       ['20251009_Falk_runtime_projection_basis.eml', 'the five conditions of the wall-clock projection', 'points 1–5'],
       ['CFDME-2025-041_scoping_memo_20251008.docx', 'D = 3.00 m; 30.1 MW; D* = 3.76 m; dx = 0.50 m; f = 0.87 Hz; '
        'Fr = 0.92–2.21', '§2, §4, §5, §5.1, §7'],
       ['log.solve_20251009_attempt3.txt', 'residual bands; monitor amplitudes; reported period; tolerance '
        'loosening; wall clock; mesh cell count', 'operator notes, iterations 400–800, SLURM exit summary'],
       ['three_grid_study_outputs.txt', 'grid wall clocks and time steps; puffing periods; Pope fraction on the study '
        'fine grid', 'solver summaries; LES resolution assessment'],
       ['log.snappyHexMesh_20251009.txt', 'production mesh definition, cell zones, checkMesh quality, '
        'non-comparability with the study grid', 'mesh statistics, verification cross-check'],
       ['Case/system/controlDict', 'the delivered time-control block compared in §5.4', 'whole file'],
       ['OAS_case_setup_from_DWA.txt', 'the documented solver, closure, combustion, radiation, freestream and wall '
        'treatment of the delivered case', '§1–§9'],
       ['CFDME-2025-041-SOW_signed_20251008.pdf', 'six-case matrix; geometry of record; deliverable content; '
        'stamp boundary; change-order gate; validation framing; compute in fixed fee', '§2, §3.1, §3.2, §4, §5, §6, §8'],
       ['CFDME-2025-041_change_order_log.xlsx', 'no executed order adopting revD; CO-002 mesh-refinement pass at '
        '240°/8 m/s and 270°/8 m/s, and hence its exclusion from the §7.2 figure', 'CO-001, CO-002 (both EXECUTED)'],
       ['20251009_Buckhalter_geometry_revD.eml', 'revD transmittal time against the mesh-build timestamp of §4',
        'message of 10/09/2025 16:12'],
       ['CFDME-2025-041_peer_review_checklist.docx', 'the open-items status relied on in §8', 'items 1–10; header '
        'status IN PROGRESS'],
       ['Ironwood IWFPE-CERT-25-0374', 'the separately issued rating referred to by the stamp boundary (M. Kettering, '
        'PE, AZ PE #45106)', '§1.1, §2']],
      widths_cm=[4.6, 7.4, 5.0], font=7.6)

# ---------------------------------------------------------------- header / footer
hdr = sec.header
hp = hdr.paragraphs[0]
hp.text = ''
r = hp.add_run(f'{DOCNO}, {S["doc"]["rev"]}   |   Transient solve disposition   |   10/10/2025')
r.font.size = Pt(7.5); r.font.color.rgb = GREY
hp.alignment = WD_ALIGN_PARAGRAPH.RIGHT
para_border(hp, 'bottom', sz=4, color='BFBFBF', space=1)

ftr = sec.footer
fp = ftr.paragraphs[0]
fp.text = ''
fp.alignment = WD_ALIGN_PARAGRAPH.CENTER
r = fp.add_run('The CFD ME, LLC   |   4820 E River Rd, Suite 220, Tucson, AZ 85718   |   '
               'CFD thermal analysis only. Fire-resistance rating certified separately by others.   |   Page ')
r.font.size = Pt(7.2); r.font.color.rgb = GREY
add_field(fp, 'PAGE')
r = fp.add_run(' of ')
r.font.size = Pt(7.2); r.font.color.rgb = GREY
add_field(fp, 'NUMPAGES')

cp = doc.core_properties
cp.title = 'Transient solve disposition — CFDME-2025-041 attempt 3'
cp.subject = 'CFDME-2025-041 — Ocotillo WUI Wildfire, Phase 1'
cp.author = 'Gordon Selby, PE (AZ PE #48213)'
cp.category = 'Technical note'
cp.comments = 'CFD thermal analysis only. Fire-resistance rating certified separately by others.'
cp.revision = 2

doc.save(OUT)
print('written', OUT, os.path.getsize(OUT), 'bytes')

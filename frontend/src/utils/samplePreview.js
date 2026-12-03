// Sample preview payload ONLY for inspecting the Circular Card UI when no live circular has been run yet.
// Clearly marked "Sample Preview" in the UI so it is never mistaken for live extraction output.

export const SAMPLE_PREVIEW_DATA = {
  isSamplePreview: true,
  from_cache: false,
  review_status: 'unreviewed',
  ocr_warnings: [],
  two_key_notes: [
    'Sample Preview Mode: upload a real circular and set an API key in .env for live results.',
  ],
  sentences: [
    {
      id: 'S1',
      page: 1,
      source: 'ocr',
      text: 'Department of Personnel and Training (Training Division), Government of India.',
      bbox: { x0: 0.22, y0: 0.08, x1: 0.78, y1: 0.16 },
    },
    {
      id: 'S2',
      page: 1,
      source: 'ocr',
      text: 'Extension of the last date for submission of applications for the 12-Month Hybrid Programme on Public Policy and Management (PPM) during 2026-27 at MDI Gurugram.',
      bbox: { x0: 0.11, y0: 0.36, x1: 0.87, y1: 0.43 },
    },
    {
      id: 'S3',
      page: 1,
      source: 'ocr',
      text: 'In continuation of circulars dated 14.05.2026, 07.07.2026, 13.08.2026 and 14.09.2026, the last date for receipt of applications has been extended from 16.11.2026 to 30.12.2026.',
      bbox: { x0: 0.11, y0: 0.48, x1: 0.88, y1: 0.58 },
    },
    {
      id: 'S4',
      page: 1,
      source: 'ocr',
      text: 'The commencement date of the programme shall remain unchanged, i.e. 11.01.2027.',
      bbox: { x0: 0.11, y0: 0.58, x1: 0.84, y1: 0.62 },
    },
    {
      id: 'S5',
      page: 1,
      source: 'ocr',
      text: 'Eligible officers may download the application form from trgdiv.dopt.gov.in or www.mdi.ac.in.',
      bbox: { x0: 0.11, y0: 0.64, x1: 0.86, y1: 0.75 },
    },
  ],
  card: {
    language: 'en',
    title: 'Sample Preview: 12-Month Hybrid Programme on Public Policy and Management (PPM)',
    issuing_body: 'Department of Personnel and Training (DoPT), Government of India',
    deadline: {
      value: '30.12.2026',
      source_ids: ['S3'],
      status: 'verified',
    },
    applies_to: [
      {
        text: 'Eligible officers in Central Ministries, Departments, State Governments, and Union Territories.',
        source_ids: ['S5'],
      },
    ],
    documents: [
      {
        text: 'Completed PPM application form downloaded from DoPT or MDI website.',
        source_ids: ['S5'],
      },
    ],
    steps: [
      {
        text: 'Check eligibility and earlier circular rules from 14.05.2026.',
        source_ids: ['S3'],
      },
      {
        text: 'Download the application form from trgdiv.dopt.gov.in or www.mdi.ac.in.',
        source_ids: ['S5'],
      },
      {
        text: 'Submit the application on or before 30.12.2026 (programme starts 11.01.2027).',
        source_ids: ['S3', 'S4'],
      },
    ],
    money: [],
    warnings: [
      {
        text: 'All other terms from the 14.05.2026 circular remain unchanged.',
        source_ids: ['S3'],
      },
    ],
    audio_script:
      'Sample preview. The last date to submit applications for the DoPT Public Policy and Management programme has been extended to 30 December 2026. Download the application form from the DoPT or MDI website and submit before 30 December 2026. The programme begins on 11 January 2027.',
  },
}

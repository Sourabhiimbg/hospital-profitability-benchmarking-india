# Downloads every linked source document into data\raw\<Company>\
# Run from the project folder:  powershell -ExecutionPolicy Bypass -File download_reports.ps1
$ErrorActionPreference = "Continue"
[Net.ServicePointManager]::SecurityProtocol = [Net.SecurityProtocolType]::Tls12
$ua = "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120 Safari/537.36"
$root = Split-Path -Parent $MyInvocation.MyCommand.Path
$ok = 0; $fail = @()
$docs = @(
  @("D001","data/raw/Apollo/Apollo_FY2021_AR.pdf","https://drupal-cdn-hfaeddcdbng5hfbg.a01.azurefd.net/sites/default/files/2025-02/ahel-ar21-full-report-eversion-20210811-.pdf"),
  @("D002","data/raw/Apollo/Apollo_FY2022_AR.pdf","https://drupal-cdn-hfaeddcdbng5hfbg.a01.azurefd.net/sites/default/files/2025-02/ahel-ar22-full-report-final--20220802-.pdf"),
  @("D003","data/raw/Apollo/Apollo_FY2023_AR.pdf","https://drupal-cdn-hfaeddcdbng5hfbg.a01.azurefd.net/sites/default/files/2025-02/annual-report-fy-2022-2023_0.pdf"),
  @("D004","data/raw/Apollo/Apollo_FY2024_AR.pdf","https://drupal-cdn-hfaeddcdbng5hfbg.a01.azurefd.net/sites/default/files/2025-02/annual-report-fy2023-2024_0.pdf"),
  @("D005","data/raw/Apollo/Apollo_FY2025_AR.pdf","https://drupal-cdn-hfaeddcdbng5hfbg.a01.azurefd.net/sites/default/files/2025-08/annual-report_2025--1---1-.pdf"),
  @("D007","data/raw/Apollo/Apollo_FY2022_Q4Deck.pdf","https://www.apollohospitals.com/apollo_pdf/AHEL-Investor-Presentation-March-22-INR-V1.pdf"),
  @("D008","data/raw/Apollo/Apollo_FY2023_Q4Deck.pdf","https://www.apollohospitals.com/apollo_pdf/AHEL-Investor-Presentation-March-23-INR.pdf"),
  @("D010","data/raw/Apollo/Apollo_FY2025_Q4Deck.pdf","https://www.apollohospitals.com/sites/default/files/2025-07/ahel-investor-presentation-march25-inr.pdf"),
  @("D011","data/raw/Fortis/Fortis_FY2021_AR.pdf","https://www.fortishealthcare.com/investor/annual%20reports/fhl%20annual%20report%202020-21"),
  @("D012","data/raw/Fortis/Fortis_FY2022_AR.pdf","https://www.fortishealthcare.com/investor/annual%20reports/fhl%20annual%20report%202021-22"),
  @("D013","data/raw/Fortis/Fortis_FY2023_AR.pdf","https://www.fortishealthcare.com/investor/annual%20reports/fhl%20annual%20report%20fy%202022-23"),
  @("D014","data/raw/Fortis/Fortis_FY2024_AR.pdf","https://www.fortishealthcare.com/drupal-data/2024-07/FHL%20Annual%20Report%202023-24.pdf"),
  @("D015","data/raw/Fortis/Fortis_FY2025_AR.pdf","https://www.fortishealthcare.com/investor/annual%20reports/fhl%20annual%20report%202024-25"),
  @("D018","data/raw/Fortis/Fortis_FY2023_Q4Deck.pdf","https://www.fortishealthcare.com/investor/investor%20presentations%20&%20transcripts/investor%20presentation%20for%20the%20quarter%20ended%20march%2031,%202023"),
  @("D021","data/raw/Max/Max_FY2021_AR.pdf","https://d35oenyzp35321.cloudfront.net/Annual_Report_2020_21_Single_page_view_fff1439835.pdf"),
  @("D022","data/raw/Max/Max_FY2022_AR.pdf","https://d35oenyzp35321.cloudfront.net/Annual_Report_2021_22_Single_page_view_5987b7c50b.pdf"),
  @("D023","data/raw/Max/Max_FY2023_AR.pdf","https://d35oenyzp35321.cloudfront.net/Annual_Report_2022_23_Single_page_view_4e774dceaf.pdf"),
  @("D024","data/raw/Max/Max_FY2024_AR.pdf","https://max-website20-images.s3.ap-south-1.amazonaws.com/Integrated_Annual_Report_2023_24_Single_page_view_ca7bb261e3.pdf"),
  @("D025","data/raw/Max/Max_FY2025_AR.pdf","https://max-website20-images.s3.ap-south-1.amazonaws.com/FY_2024_25_Integrated_Annual_Report_8ee927b50a_7fdae7a681.pdf"),
  @("D032","data/raw/Narayana/Narayana_FY2022_AR.pdf","https://stgaccinwbsdevlrs01.blob.core.windows.net/newcorporatewbsite/stakeholder-category-details/December2023/d7v6y3skfqpCrRISEzgF.pdf"),
  @("D034","data/raw/Narayana/Narayana_FY2024_AR.pdf","https://stgaccinwbsdevlrs01.blob.core.windows.net/newcorporatewbsite/stakeholder-category-details/September2024/6IJtb2Yd1KEI3VlFmPgR.pdf"),
  @("D035","data/raw/Narayana/Narayana_FY2025_AR.pdf","https://nsearchives.nseindia.com/annual_reports/AR_27350_NH_2024_2025_A_07082025223940.pdf"),
  @("D041","data/raw/Medanta/Medanta_FY2021_RHP.pdf","https://www.medanta.org/storage/reports/December2023//aW6G14TWp8qfRe4KFXwUIRgTEJFl94-metaMy4tR2xvYmFsLUhlYWx0aC1MaW1pdGVkLVByb3NwZWN0dXMtUmVkYWN0ZWQucGRm-.pdf"),
  @("D042","data/raw/Medanta/Medanta_FY2022_AR.pdf","https://medanta.s3.ap-south-1.amazonaws.com/reports/February2024/7ov0aG1cVvb3ABXofRgaARtgFNi6bw-metaR0hMX0FubnVhbC1SZXBvcnRfRlktMjAyMS0yMi5wZGY=-.pdf"),
  @("D043","data/raw/Medanta/Medanta_FY2023_AR.pdf","https://medanta.s3.ap-south-1.amazonaws.com/reports/December2023/o99h1VE7bqVvc8bno3DrTCsJl9SNc7-metaR0hMIEFubnVhbCBSZXBvcnQgRlkgMjAyMi0yMy5wZGY=-.pdf"),
  @("D044","data/raw/Medanta/Medanta_FY2024_AR.pdf","https://medanta.s3.ap-south-1.amazonaws.com/reports/August2024/WpMwzemGCfmfCyjgiGyPFamjDFP4Wr-metaR0hMIEFubnVhbCBSZXBvcnQgRlkgMjAyMy0yNC5wZGY=-.pdf"),
  @("D045","data/raw/Medanta/Medanta_FY2025_AR.pdf","https://medanta.s3.ap-south-1.amazonaws.com/reports/August2025/OTjKWKTwYUsJa6ckQhRc43Yg9Glpug-metaTWVkYW50YSBBUiAyMDI1X0ZpbmFsLnBkZg==-.pdf"),
  @("D046","data/raw/Medanta/Medanta_FY2023_Q4Deck.pdf","https://www.medanta.org/storage/reports/January2024/Nf1bHJYCEmsqV01ORq0GP2EIuVHec0-metaTWVkYW50YSBJbnZlc3RvciBQcmVzZW50YXRpb24gUTQgRlkyM18yNyBNYXkgMjAyMy5wZGY=-.pdf")
)
foreach ($d in $docs) {
  $out = Join-Path $root ($d[1] -replace "/","\")
  New-Item -ItemType Directory -Force -Path (Split-Path $out) | Out-Null
  if (Test-Path $out) { Write-Host "skip  $($d[0]) already downloaded"; $ok++; continue }
  Write-Host "get   $($d[0]) -> $($d[1])"
  try { Invoke-WebRequest -Uri $d[2] -OutFile $out -UserAgent $ua -TimeoutSec 300 -UseBasicParsing; $ok++ }
  catch { Write-Host "FAIL  $($d[0]): $($_.Exception.Message)" -ForegroundColor Red; $fail += $d[0] }
}
Write-Host ""; Write-Host "Downloaded: $ok of $($docs.Count)" -ForegroundColor Green
if ($fail.Count -gt 0) { Write-Host "Failed (open the URL in source_log.xlsx and save manually): $($fail -join ", ")" -ForegroundColor Yellow }
Write-Host "Next: mark Downloaded? = Y in data\raw\source_log.xlsx"
Read-Host "Press Enter to close"
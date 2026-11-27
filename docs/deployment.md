# Local audit workflow
CPython 3.11+, standard library and SQLite. No package downloads, accounts, server, TLS certificates or API secrets. Build check: python3 -m compileall -q access. The start command is python3 -m access --help. Run the README demonstration on Linux. On Windows:
```powershell
Set-Location "$HOME\Downloads"
Expand-Archive .\R1-Access.zip -DestinationPath .\RIZ-Access-Release
Set-Location .\RIZ-Access-Release\r1-access
code .
py -3 -m unittest discover -s tests -v
py -3 -m access --db runtime/demo.db scan campus-events examples/baseline.html
py -3 -m access --db runtime/demo.db scan campus-events examples/revision.html
py -3 -m access --db runtime/demo.db export 2 runtime/review.html
Start-Process .\runtime\review.html
```
Use a current browser for the report. For a real review open the actual page in an authorized environment and perform the manual tasks separately. Cite the actual browser and assistive technology in each note. Files read as source are never executed or fetched. The default DB lives in ~/.local/share/r1-access/audits.sqlite3. Select another via --db or R1_ACCESS_DB.
Stop all audit processes before copying a DB backup. Verify restoration using show on the last audit ID. Update in a separate directory and compare the sample regression before switching. Retain previous source and matching DB for rollback. Any encrypted backup must be accessible only to the authorized reviewer. Check source encoding, size (1 MiB cap), supported markup depth and page key if parsing fails. The export requires a new filename and an existing parent directory. Windows host testing, modern mobile browsers and hosted CI are pending.

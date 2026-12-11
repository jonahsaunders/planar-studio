#!/usr/bin/env bash
set -euo pipefail
# The hosted image normally has the shared libraries. Only invoke the OS
# package manager on an image that actually needs them.
npx playwright install chromium
probe() {
  node --input-type=module -e 'import {chromium} from "playwright"; const b=await chromium.launch(); await b.close();'
}
if ! probe; then
  npx playwright install-deps chromium
  probe
fi

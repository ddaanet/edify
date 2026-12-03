## Current task

Checking that edify 0.5.0 installs without a GitHub SSH key. The release switched the memory submodule and its nested tier to https urls, and only a credential-less recursive clone of the published repository shows that the whole chain resolves. First action: run the clone command under "Verification" in `inbox/brief-https-submodule-urls.md` and confirm that it exits 0 with `memory/ddaanet/` populated.

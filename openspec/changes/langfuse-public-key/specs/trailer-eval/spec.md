## MODIFIED Requirements

### Requirement: Comparison failure
The comparison SHALL exit 2, name the failed stage on stderr and print no report when a ref cannot be resolved, a request
set is missing or corrupt, the Lampa set cannot be read in full, a version fails to run, or the command itself fails.

#### Scenario: Unknown ref
- **WHEN** `--base` names a ref that does not exist
- **THEN** the command exits 2, names the ref and prints no report

#### Scenario: Corrupt request set
- **WHEN** a request set is missing, is not valid JSON or breaks the set format
- **THEN** the command exits 2 and prints no report

#### Scenario: Lampa set unavailable
- **WHEN** the Langfuse keys are absent or empty, a request to Langfuse fails, the dataset is empty, or the received items do not
  match the total Langfuse reports
- **THEN** the command exits 2 and prints no report

#### Scenario: Project id as the public key
- **WHEN** `LANGFUSE_PUBLIC_KEY` holds the id of the Langfuse project
- **THEN** the command exits 2, names the variable and prints no report

#### Scenario: Version fails to run
- **WHEN** one version raises while handling a request
- **THEN** the command exits 2 and names the version that failed, even when the other version runs without one

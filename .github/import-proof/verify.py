from pathlib import Path
import os
import subprocess
import sys
import xml.etree.ElementTree as ET

source = Path('LlamaApp.LlamaCpp/LocalModelImport.cs')
original = source.read_bytes()
phase = sys.argv[1]
baseline = phase == 'baseline'
layout_baseline = phase == 'layout-baseline'
test_filter = 'FullyQualifiedName~LocalModelImportFailureTests&FullyQualifiedName!~Windows&FullyQualifiedName!~LockedSource&FullyQualifiedName!~Layout'
if layout_baseline:
    test_filter = 'FullyQualifiedName~LocalModelImportFailureTests&FullyQualifiedName~Layout'
    if os.name != 'nt':
        test_filter += '&FullyQualifiedName!~Windows'
elif not baseline:
    test_filter = ('FullyQualifiedName~LocalModelImport' if os.name == 'nt' else
                   'FullyQualifiedName~LocalModelImportFailureTests&FullyQualifiedName!~Windows')
report_name = 'import-' + phase + '.trx'
try:
    if baseline:
        source.write_bytes(subprocess.check_output(['git', 'show', 'b7280b679d2eccdf0793ad0a094b846853cb2692:' + source.as_posix()]))
    if layout_baseline:
        source.write_bytes(subprocess.check_output(['git', 'show', '45c4da294b6f281e6874db6139266330cf4c1026:' + source.as_posix()]))
    result = subprocess.run([
        'dotnet', 'test', 'LlamaApp.LlamaCpp.Tests/LlamaApp.LlamaCpp.Tests.csproj', '-c', 'Release',
        '-p:RestoreLockedMode=true', '--filter', test_filter,
        '--logger', 'trx;LogFileName=' + report_name, '--logger', 'console;verbosity=normal'])
    reports = list(Path('LlamaApp.LlamaCpp.Tests/TestResults').glob(report_name))
    assert len(reports) == 1, 'Missing test report'
    tests = ET.parse(reports[0]).getroot().findall('.//{*}UnitTestResult')
    failed = [x for x in tests if x.attrib['outcome'] == 'Failed']
    passed = [x for x in tests if x.attrib['outcome'] == 'Passed']
    print('IMPORT_PROOF', phase, 'passed=', len(passed), 'failed=', len(failed), flush=True)
    if baseline:
        assert result.returncode != 0 and len(failed) == 5 and len(passed) == 7, 'Unexpected baseline failures'
        assert all('FailedCompanion_' in x.attrib['testName'] or 'BrokenSource_' in x.attrib['testName'] for x in failed)
        print('Verified baseline: five import-preservation failures and seven passing controls.')
    elif layout_baseline:
        expected = (9, 3) if os.name == 'nt' else (8, 2)
        assert result.returncode != 0 and (len(failed), len(passed)) == expected, 'Unexpected layout baseline results'
        assert all('Layout' in x.attrib['testName'] for x in failed)
    else:
        minimum = 63 if os.name == 'nt' else 24
        assert result.returncode == 0 and not failed and len(passed) >= minimum, 'Fixed tests failed'
        print('Verified fixed imports:', len(passed), 'passing tests.')
finally:
    source.write_bytes(original)

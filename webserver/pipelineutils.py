
import json
import os
import re

# 'all', or comma-separated integers/ranges such as '0,2-5'. Kept in step with
# parse_z_spec() in cppipeline2 server/database.py, which does the selection.
_Z_PLANE_RE = re.compile(r'all|-?\d+(\s*-\s*-?\d+)?(\s*,\s*-?\d+(\s*-\s*-?\d+)?)*', re.IGNORECASE)


def normalize_z_plane(z_plane, runs_on_cppipeline2):
    """
    Validate the z-plane field and return the value to store in meta['z']
    ('' means the backend's default, the middle plane).

    'all' and ranges beyond the real planes are resolved by cppipeline2
    (Pelle). cp_pipeline (k8s/Haswell) can't parse 'all', so it is refused there.
    runs_on_cppipeline2: True when run_on_pelle/run_on_uppmax/run_on_hpcdev is set,
    the flags cp_pipeline uses to skip an analysis. Drop this check once the
    cppipeline2 kube backend replaces cp_pipeline.
    """
    z = str(z_plane or '').strip()
    if not z:
        return ''
    if not _Z_PLANE_RE.fullmatch(z):
        # 'all' is accepted but not advertised until cppipeline2 prod supports it
        raise ValueError(f"Invalid z-plane '{z}': use integers/ranges like 0,2-5")
    if z.lower() == 'all':
        if not runs_on_cppipeline2:
            raise ValueError("z-plane 'all' is only supported on Pelle (cppipeline2), "
                             "not on the Kubernetes/Haswell pipeline")
        return 'all'
    return z


def veify_analysis_pipeline_meta(meta):
    pipeline_path = '/cpp_work/pipelines/'

    for obj in json.loads(meta):
        if 'pipeline_file' in obj:
            pipeline_file = obj['pipeline_file']
            if not os.path.isfile(os.path.join(pipeline_path, pipeline_file)):
                raise ValueError(f'Pipeline file does not exist: {pipeline_file}')

    # else return ok
    return "OK"

def parse_string_of_num_and_ranges(input: str):
    """
    Take a string like '2-5,7,15-17,12' and turn it into a list [2, 3, 4, 5, 7, 12, 15, 16, 17]
    """

    if input.startswith("-"):
        return [input]

    numbers = set()

    for element in input.split(','):
        parts = [int(x) for x in element.split('-')]
        if len(parts) == 1:
            numbers.add(parts[0])
        else:
            for part in range(min(parts), max(parts) + 1):
                numbers.add(part)

    return list(numbers)
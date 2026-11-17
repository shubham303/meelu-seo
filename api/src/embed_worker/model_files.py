from huggingface_hub import hf_hub_download
from huggingface_hub.errors import LocalEntryNotFoundError


def model_file(model_id, filename):
    try:
        return hf_hub_download(model_id, filename, local_files_only=True)
    except LocalEntryNotFoundError:
        return hf_hub_download(model_id, filename)

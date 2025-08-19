import yaml

def check_is_java(filename):
    if not filename.endswith("project.yaml"):
        return None
    with open (filename, "r") as f:
        try:
            project = yaml.safe_load(f)
        except:
            return None
    if project.get("language", None) != "java":
        return None
    print(f"Java project found: {filename}")
    return project
    
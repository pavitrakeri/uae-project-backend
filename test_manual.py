import sys
from app.services.validators.format_validator import check_format
from app.services.validators.resolution_validator import check_resolution
from app.services.validators.blur_validator import check_blur
from app.services.validators.face_validator import check_face
from app.services.validators.face_mesh_validator import check_face_mesh
from app.services.validators.glasses_validator import check_glasses
from app.services.validators.background_validator import check_background
from app.services.validators.brightness_validator import check_brightness

def main():
    if len(sys.argv) < 2:
        print("Usage: python test_manual.py <path_to_image>")
        sys.exit(1)

    file_path = sys.argv[1]

    print(f"Testing image: {file_path}")
    print("-" * 40)
    
    results = []
    
    try:
        results.append(check_format(file_path))
    except Exception as e:
        print(f"Error running check_format: {e}")

    try:
        results.append(check_resolution(file_path))
    except Exception as e:
        print(f"Error running check_resolution: {e}")
        
    try:
        results.append(check_blur(file_path))
    except Exception as e:
        print(f"Error running check_blur: {e}")

    try:
        results.append(check_face(file_path))
    except Exception as e:
        print(f"Error running check_face: {e}")

    try:
        results.append(check_face_mesh(file_path))
    except Exception as e:
        print(f"Error running check_face_mesh: {e}")

    try:
        results.append(check_glasses(file_path))
    except Exception as e:
        print(f"Error running check_glasses: {e}")

    try:
        results.append(check_background(file_path))
    except Exception as e:
        print(f"Error running check_background: {e}")

    try:
        results.append(check_brightness(file_path))
    except Exception as e:
        print(f"Error running check_brightness: {e}")

    for res in results:
        print(res.model_dump_json(indent=2))
        print("-" * 40)

if __name__ == "__main__":
    main()

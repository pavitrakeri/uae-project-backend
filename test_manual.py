import sys
from app.services.validators.format_validator import check_format
from app.services.validators.resolution_validator import check_resolution
from app.services.validators.blur_validator import check_blur
from app.services.validators.face_validator import check_face
from app.services.validators.face_mesh_validator import check_face_mesh
from app.services.validators.glasses_validator import check_glasses
from app.services.validators.background_validator import check_background
from app.services.validators.brightness_validator import check_brightness
from app.services.validators.ocr_validator import check_ocr_readability

from app.services.auto_corrector import auto_correct_image

def run_checks(file_path):
    results = []
    
    def try_check(check_func):
        try:
            results.append(check_func(file_path))
        except Exception as e:
            print(f"Error running {check_func.__name__}: {e}")

    try_check(check_format)
    try_check(check_resolution)
    try_check(check_blur)
    try_check(check_face)
    try_check(check_face_mesh)
    try_check(check_glasses)
    try_check(check_background)
    try_check(check_brightness)
    try_check(check_ocr_readability)
    
    return results

def main():
    if len(sys.argv) < 2:
        print("Usage: python test_manual.py <path_to_image>")
        sys.exit(1)

    original_file_path = sys.argv[1]

    print(f"Testing original image: {original_file_path}")
    print("=" * 60)
    
    results = run_checks(original_file_path)
    
    for res in results:
        print(res.model_dump_json(indent=2))
        print("-" * 40)
        
    failed_checks = [r.check_name for r in results if not r.passed]
    all_fixable = all(r.fixable for r in results if not r.passed)
    
    if failed_checks and all_fixable:
        print("\n\n" + "=" * 60)
        print("ATTEMPTING AUTO-CORRECTION...")
        print("=" * 60)
        
        corrected_path = auto_correct_image(original_file_path, failed_checks)
        if corrected_path != original_file_path:
            print(f"\nAuto-corrected image saved to: {corrected_path}")
            print("\nRe-running validation on corrected image:")
            print("=" * 60)
            
            new_results = run_checks(corrected_path)
            for res in new_results:
                print(res.model_dump_json(indent=2))
                print("-" * 40)
        else:
            print("No corrections were applied.")
    elif failed_checks:
        print("\nImage failed validation with UNFIXABLE issues.")
    else:
        print("\nImage passed all validations perfectly!")

if __name__ == "__main__":
    main()

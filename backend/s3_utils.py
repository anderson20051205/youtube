import os
import boto3

s3 = boto3.client('s3', region_name=os.getenv("AWS_REGION", "us-east-2"))
BUCKET = os.getenv("S3_BUCKET", "andertube-videos-2026")

def subir_a_s3(archivo_local, nombre_s3, tipo):
    try:
        s3.upload_file(archivo_local, BUCKET, nombre_s3, 
                      ExtraArgs={'ContentType': tipo})
        return f"https://{BUCKET}.s3.amazonaws.com/{nombre_s3}"
    except Exception as e:
        print(f"Error S3: {e}")
        return None

def eliminar_de_s3(nombre_s3):
    try:
        s3.delete_object(Bucket=BUCKET, Key=nombre_s3)
        return True
    except:
        return False

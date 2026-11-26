from PIL import Image
import os
from io import BytesIO

def save_photo(img_data, user_id, send_time):
        if isinstance(img_data, bytes):
            img = Image.open(BytesIO(img_data))
        else:
            img = Image.open(img_data)  # на случай передачи BytesIO
        name_photo = f'photo_{user_id}_{send_time}.png'
        folder_name = f'imgs/folder_{user_id}'
        os.makedirs(folder_name, exist_ok=True)
        save_path = os.path.join(folder_name, name_photo)
        img.save(save_path)
        save_path = folder_name + '/' + name_photo
        return save_path
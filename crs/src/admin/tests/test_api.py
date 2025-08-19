import unittest
import requests
import time
from config import ADMIN_API_URL


def get_first_project_config(url):
    response = requests.get(url)
    if response.status_code == 200:
        return response.json()
    else:
        return None


class TestResourceAPI(unittest.TestCase):
    API_URL = 'http://127.0.0.1:5000/resources'
    RESOURCE_OBJ = {
        'NumCPU': 4,
        'GBMemory': 16,
        'GBDisk': 200,
        'NumRunningJobs': 0,
        'Desc': 'Test resource'
    }

    def test_1_add_resource(self):
        response = requests.post(self.API_URL, json=self.RESOURCE_OBJ)
        print(response.json())
        self.assertEqual(response.status_code, 201)
        self.assertIn('Resource added successfully!',
                      response.json()['message'])

    def test_2_get_resources(self):
        time.sleep(1)
        response = requests.get(self.API_URL)
        self.assertEqual(response.status_code, 200)
        print(response.json())
        self.assertIsInstance(response.json(), list)
        # Checking that at least one resource exists
        self.assertGreater(len(response.json()), 0)

    def test_3_update_resource(self):
        # Assuming you know an ID or get it from the previous test
        time.sleep(1)
        test_id = 1  # You should adjust this based on actual IDs in your database
        updated_fields = {'GBDisk': 250}
        response = requests.put(
            f"{self.API_URL}/{test_id}", json=updated_fields)
        self.assertEqual(response.status_code, 200)
        print(response.json())
        self.assertIn('Resource updated successfully!',
                      response.json()['message'])

    def test_4_get_proj_info(self):
        # Call the function
        response = get_first_project_config(ADMIN_API_URL)
        print(response)
        # Check the response
        self.assertIsNotNone(response)


if __name__ == '__main__':
    try:
        response = requests.post("http://127.0.0.1:5000/resources", json={
            'NumCPU': 4,
            'GBMemory': 16,
            'GBDisk': 200,
            'NumRunningJobs': 0,
            'Desc': 'Test resource'
        })
        print(response.json())
    except Exception:
        print("API server is not running")

    unittest.main()

import json
import os
from unittest.mock import Mock, patch

from django.test import Client, TestCase
from django.urls import reverse


class AIChatCsrfTests(TestCase):
    def test_chat_rejects_post_without_csrf_token(self):
        client = Client(enforce_csrf_checks=True)

        response = client.post(
            reverse("ai_assistant:chat"),
            data=json.dumps({"message": "Hello"}),
            content_type="application/json",
        )

        self.assertEqual(response.status_code, 403)

    @patch.dict(os.environ, {"OPENAI_API_KEY": "test-key"}, clear=False)
    @patch("ai_assistant.views.OpenAI")
    def test_chat_accepts_valid_csrf_token(self, mock_openai):
        completion = Mock()
        completion.choices = [Mock(message=Mock(content="Здравствуйте!"))]

        client_instance = Mock()
        client_instance.chat.completions.create.return_value = completion
        mock_openai.return_value = client_instance

        client = Client(enforce_csrf_checks=True)
        home_response = client.get(reverse("public:home"))

        self.assertIn("csrftoken", home_response.cookies)
        csrf_token = home_response.cookies["csrftoken"].value

        response = client.post(
            reverse("ai_assistant:chat"),
            data=json.dumps({"message": "Hello"}),
            content_type="application/json",
            HTTP_X_CSRFTOKEN=csrf_token,
        )

        self.assertEqual(response.status_code, 200)
        self.assertJSONEqual(response.content, {"reply": "Здравствуйте!"})

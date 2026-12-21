from unittest.mock import MagicMock, patch
from premium.client import PremiumClient


def test_verify_license_success():
    client = PremiumClient("http://127.0.0.1:5000")
    mock_resp = MagicMock()
    mock_resp.json.return_value = {"valid": True, "plan": "trial"}
    mock_resp.raise_for_status = MagicMock()
    with patch.object(client.session, "post", return_value=mock_resp):
        res = client.verify_license("DEMO-KEY")
        assert res.get("valid") is True

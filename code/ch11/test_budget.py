"""Step N1 stops before a model request if no old message can go."""
from unittest.mock import patch
import session

with patch.object(session.compact, "count", return_value=2001), \
     patch.object(session.agent, "chat") as chat:
    try:
        session.session("unused", True)
    except RuntimeError as e:
        assert "over budget" in str(e)
    else:
        raise AssertionError("sent an oversized first question")
    chat.assert_not_called()

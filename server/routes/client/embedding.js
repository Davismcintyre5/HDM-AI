// ====================================================================================================
// HDM AI Server — /api/v1/embedding
// ====================================================================================================

const router = require('express').Router();
const ctrl = require('../../controllers/client/embeddingController');
const projectAuth = require('../../middleware/projectAuth');

router.post('/', projectAuth('embedding'), ctrl.embed);

module.exports = router;